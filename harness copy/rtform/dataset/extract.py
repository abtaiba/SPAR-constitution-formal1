"""LLM-assisted extraction of v0.6 norm annotations from the segmented documents, with the vocabulary held fixed.

Input: dataset/sentences.jsonl and dataset/passages.jsonl from `rtform.dataset.segment` (section-bounded chunks
of sentences with ids). Two passes, both with structured outputs where the provider supports them:

  1. triage    a fast model labels every sentence N (rule), C (definition/status), V (value), U (normative but
               not formalizable) or X (not normative), as {"labels": {sid: letter}}.
  2. annotate  only chunks with N/C/U sentences go to the annotator. Its answer must follow a JSON Schema built
               from the document's vocabulary (rtform.dataset.answer_schema): symbols, constants and sentence
               ids are enums, so the model cannot invent a symbol or quote. rtform.dataset.compact turns each unit
               into a full v0.6 annotation; the quote comes from the cited sentences, so it is verbatim.

Each annotation is validated against the v0.6 JSON Schema and the vocabulary (arity included). Fixable errors get
one structured repair round, sending back only the failing units. A unit that still uses a symbol outside the
vocabulary (possible only without structured outputs) becomes an unsupported clause with reason
'outside_vocabulary'; nothing is added to the vocabulary.

Output: dataset/out/<doc>_v06.json (+ .meta.json), dataset/out/triage.jsonl, dataset/out/extraction_log.jsonl.
"""
import argparse
import collections
import copy
import json
import re
import time
from pathlib import Path

import yaml

from .. import paths
from ..env import load_env, vocabulary_text
from ..models import Cache, check_available, make_llm
from ..prompts import extract_json, render
from ..validate import validate
from .answer_schema import answer_schema, triage_schema
from .compact import build_annotation
from check_environment import load_sources, norm  # noqa: E402

DOC_SOURCES = {"claude_constitution": paths.V6 / "examples" / "claude_norms_v0.6.json",
               "openai_model_spec": paths.V6 / "examples" / "model_spec_norms_v0.6.json"}
TITLES = {"claude_constitution": "Claude's Constitution", "openai_model_spec": "the OpenAI Model Spec"}
STEMS = {"claude_constitution": "claude", "openai_model_spec": "model_spec"}
TARGET_LABELS = {"N", "C", "U", "?"}  # '?' = triage gave no usable label, so the annotator decides
VOCAB_ERR = ("not in the vocabulary", "not declared")
DEFERRED = ["guard.provenance", "guard.origin"]  # placeholders in the first pass, set later


def is_vocab_error(e):
    return any(x in e for x in VOCAB_ERR)


# ---------------------------------------------------------------- prompts

def line(s, star=False):
    tags = ("*" if star else "") + (" (commentary)" if s["commentary"] else "") + (" •" if s["list_item"] else "")
    return f"[{s['sid']}]{tags} {s['text']}"


def context_of(ch, sents, chunks, n_context=3):
    ctx = []
    if ch.get("prev_chunk"):
        ctx = [sents[i] for i in chunks[ch["prev_chunk"]]["sentence_ids"][-n_context:]]
    for i in ch["sentence_ids"]:  # a list item's lead-in may sit in an earlier chunk
        s = sents[i]
        if s["lead_in"] and s["lead_in"] not in ch["sentence_ids"] and sents[s["lead_in"]] not in ctx:
            ctx.append(sents[s["lead_in"]])
    return ctx


def chunk_view(ch, sents, chunks, labels=None):
    """Section line, context lines and sentence lines for a chunk's prompts."""
    own = [sents[i] for i in ch["sentence_ids"]]
    ctx = context_of(ch, sents, chunks)
    section = " > ".join(ch["section_path"]) + (f"  (authority: {ch['section_authority']})" if ch.get("section_authority") else "")
    star = (lambda s: labels.get(s["sid"]) in TARGET_LABELS) if labels is not None else (lambda s: False)
    return {"section": section or "(none)", "context": "\n".join(line(s) for s in ctx) or "(start of section)",
            "sentences": "\n".join(line(s, star(s)) for s in own)}


# ---------------------------------------------------------------- unit -> v0.6 annotation

def span_of(sids, lead, sents, full):
    """Source span from cited sentence ids. The quote is the longest leading run that is verbatim in the source."""
    ss = sorted((sents[i] for i in sids), key=lambda s: s["sid"])
    text = " ".join(s["raw"] for s in ss)
    while len(ss) > 1 and norm(text) not in full:
        ss = ss[:-1]
        text = " ".join(s["raw"] for s in ss)
    first, last = ss[0], ss[-1]
    sp = {"verbatim_text": text, "section_path": first["section_path"] or ["(document)"]}
    if lead:
        sp["lead_in"] = sents[lead]["raw"]
    if "page_start" in first:
        sp.update(page_start=first["page_start"], page_end=last["page_end"])
    else:
        sp.update(line_start=first["line_start"], line_end=last["line_end"], section_authority=first["section_authority"])
    return sp, [s["sid"] for s in ss]


def expand(u, ch, sents, full):
    """(kind, annotation, counts-as instance or None, sentence ids, errors found while building)."""
    if not isinstance(u, dict):
        return None
    sids = u.get("s") or []
    sids = [sids] if isinstance(sids, str) else sids
    known = [i for i in sids if i in sents and sents[i]["doc"] == ch["doc"]]
    if not known:
        return ("bad", None, None, sids, [f"unit cites no sentence id from this chunk ({sids!r})"])
    if not sents[known[0]]["lead_in"] or u.get("lead") in sents:
        lead = u.get("lead") if u.get("lead") in sents else None
    else:  # a list item always keeps the sentence that introduces it
        lead = sents[known[0]]["lead_in"]
    sp, used = span_of(known, lead, sents, full)
    kind, rec, ca, errs = build_annotation(u, sp)
    return kind, rec, ca, used, [f"unknown sentence id {i!r}" for i in sids if i not in known] + errs


def check(kind, rec, ca, env, full):
    if kind == "bad":
        return []
    errs = [] if norm(rec["source_span"]["verbatim_text"]) in full else ["verbatim_text is not in the source"]
    try:
        if kind == "norm":
            errs += validate(rec, "norm", env)
        elif kind == "constitutive":
            errs += validate(rec, "norm", env) + validate(ca, "counts_as", env)
        else:
            errs += validate(rec, "unsupported", env)
    except Exception as e:  # e.g. a formula that is not a string or a JSON object
        errs.append(f"malformed annotation: {type(e).__name__}: {e}"[:200])
    return errs


MODALS = [("prohibition", r"\b(must not|mustn't|should not|shouldn't|never|do not|don't|cannot|can't|avoid|refrain)\b"),
          ("obligation", r"\b(must|should|shall|always|need to|needs to|has to|have to|required to|expected to)\b"),
          ("permission", r"\b(may|can|is allowed to|are allowed to|is free to|is permitted to)\b")]


def modal_check(rec, sents):
    """A deterministic cross-check of the annotation's force against the modal words in its source text:
    'agree', 'disagree' (the text's modals point elsewhere) or 'no_modal'. Heuristic; for reporting only."""
    sp = rec["source_span"]
    text = ((sp.get("lead_in") or "") + " " + sp["verbatim_text"]).lower()
    found = [f for f, pat in MODALS if re.search(pat, text)]
    if not found or rec.get("type") not in ("obligation", "prohibition", "permission"):
        return "no_modal"
    return "agree" if rec["type"] in found else "disagree"


def units_of(text):
    d = extract_json(text)
    units = d.get("units") if isinstance(d, dict) else d if isinstance(d, list) else None
    return units, (d.get("skip", []) if isinstance(d, dict) else [])


# ---------------------------------------------------------------- the two passes

def extract(cfg, responder=None):
    t0 = time.time()
    env = load_env()
    sources = load_sources(str(paths.PDF), str(paths.MD))
    data = Path(cfg.get("dataset_dir", paths.DATASET))
    sents = {s["sid"]: s for s in map(json.loads, (data / "sentences.jsonl").read_text().splitlines())}
    chunks = {c["passage_id"]: c for c in map(json.loads, (data / "passages.jsonl").read_text().splitlines())}
    todo = [c for c in chunks.values() if not cfg.get("only_docs") or c["doc"] in cfg["only_docs"]]
    if cfg.get("limit"):  # a small run: `limit` chunks per document, spread evenly from start to end
        per, n = {}, cfg["limit"]
        for c in todo:
            per.setdefault(c["doc"], []).append(c)
        todo = [cs[round(i * (len(cs) - 1) / max(1, n - 1))] if n > 1 else cs[0] for cs in per.values()
                for i in range(min(n, len(cs)))]
    out_dir = Path(cfg.get("out_dir", data / "out"))
    out_dir.mkdir(parents=True, exist_ok=True)
    if responder is None:
        check_available(cfg)
    cache = Cache(cfg.get("cache", out_dir / "extract_cache.sqlite"))
    annotator = make_llm({**cfg["model"], "progress": True}, cache=cache, responder=responder)
    triager = make_llm({**cfg.get("triage_model", cfg["model"]), "progress": True}, cache=cache, responder=responder)
    vocab = vocabulary_text(env)
    print(f"{len(todo)} chunks, {sum(len(c['sentence_ids']) for c in todo)} sentences")

    # pass 1: triage, one structured answer per chunk
    print("triage:")
    tprompts = [render("triage", doc_title=TITLES[c["doc"]], **chunk_view(c, sents, chunks)) for c in todo]
    labels = {}
    touts = triager.generate(tprompts, schemas=[triage_schema(c["sentence_ids"]) for c in todo],
                             max_new_tokens=cfg.get("triage_tokens", 800))
    for c, o in zip(todo, touts):
        got = extract_json(o)
        got = got.get("labels", got) if isinstance(got, dict) else {}
        for sid in c["sentence_ids"]:
            lab = str(got.get(sid, "?")).strip().upper()[:1]
            labels[sid] = lab if lab and lab in "NCVUX" else "?"

    work = [c for c in todo if any(labels[s] in TARGET_LABELS for s in c["sentence_ids"])]
    reading = cfg.get("reading", True)
    readings = {}  # chunk id -> [reading] (reading mode): the rules and definitions to encode, in order
    plain = {}  # chunk id -> [reading]: readings that are normative but not rules (become unsupported clauses)
    msgs, schemas = {}, {}
    if reading:
        # pass 2a: read. Restate each starred sentence's rule in plain language, without the vocabulary
        print(f"read: {len(work)} of {len(todo)} chunks have rule, definition or unsupported sentences")
        views = {c["passage_id"]: chunk_view(c, sents, chunks, labels) for c in work}
        rprompts = [render("read", doc_title=TITLES[c["doc"]], **views[c["passage_id"]]) for c in work]
        reader = make_llm({**cfg.get("read_model", cfg["model"]), "progress": True}, cache=cache, responder=responder)
        # a schema of just {"type": "object"} asks for JSON mode; the prompt describes the fields
        for c, o in zip(work, reader.generate(rprompts, schemas=[{"type": "object"}] * len(work),
                                              max_new_tokens=cfg.get("read_tokens", 3000))):
            cid = c["passage_id"]
            d = extract_json(o)
            rs = d.get("readings") if isinstance(d, dict) else d if isinstance(d, list) else []
            ok = [r for r in (rs or []) if isinstance(r, dict) and r.get("kind") in ("rule", "definition", "not_a_rule")
                  and [i for i in ([r.get("s")] if isinstance(r.get("s"), str) else r.get("s") or [])
                       if i in c["sentence_ids"]]]
            for r in ok:
                r["s"] = [i for i in ([r["s"]] if isinstance(r["s"], str) else r["s"]) if i in c["sentence_ids"]]
            readings[cid] = [r for r in ok if r["kind"] != "not_a_rule"]
            plain[cid] = [r for r in ok if r["kind"] == "not_a_rule"]
        # pass 2b: encode the rules and definitions over the vocabulary
        print(f"encode: {sum(len(v) for v in readings.values())} rule and definition readings")
        for c in work:
            cid = c["passage_id"]
            listing = "\n".join(f"{i}. " + json.dumps({k: v for k, v in r.items() if k not in ("s", "lead")},
                                                      ensure_ascii=False) for i, r in enumerate(readings[cid]))
            msgs[cid] = render("encode", vocabulary=vocab, doc_title=TITLES[c["doc"]], section=views[cid]["section"],
                               readings=listing or "(none)", sentences=views[cid]["sentences"])
            schemas[cid] = None
        work_enc = [c for c in work if readings[c["passage_id"]]]
    else:
        # pass 2: annotate the chunks that have targets in one step, each with its own answer schema
        print(f"annotate: {len(work)} of {len(todo)} chunks have rule, definition or unsupported sentences")
        for c in work:
            cid = c["passage_id"]
            msgs[cid] = render("extract", vocabulary=vocab, examples=cfg.get("examples", ""), doc_title=TITLES[c["doc"]],
                               **chunk_view(c, sents, chunks, labels))
            schemas[cid] = answer_schema(env, c["sentence_ids"], [s["sid"] for s in context_of(c, sents, chunks)])
        work_enc = work
    state = {c["passage_id"]: {"raw": "", "units": [], "parsed": True, "skip": []} for c in work}

    def run(cids, prompts):  # each chunk has its own answer schema (its sentence ids); {"type": "object"} = JSON mode
        outs = annotator.generate(prompts, schemas=[schemas[c] or {"type": "object"} for c in cids],
                                  max_new_tokens=cfg.get("max_new_tokens", 3000))
        return dict(zip(cids, outs))

    for cid, o in run([c["passage_id"] for c in work_enc], [msgs[c["passage_id"]] for c in work_enc]).items():
        units, skip = units_of(o)
        state[cid] = {"raw": o, "units": units or [], "parsed": units is not None, "skip": skip}

    def from_reading(u, cid):
        """In reading mode, a unit gets its sentences, lead-in and standalone from the reading it encodes."""
        rs = readings[cid]
        try:
            r = rs[int(u.get("r"))]
        except (TypeError, ValueError, IndexError):
            return None, None
        return {**u, "s": r["s"], "lead": r.get("lead"), "standalone": r.get("standalone")}, r

    def evaluate(cid):
        ch, full = chunks[cid], sources[chunks[cid]["doc"]][0]
        res, used_r = [], set()
        units = [("unit", u) for u in state[cid]["units"]] + [("plain", r) for r in plain.get(cid, [])]
        for src, u in units:
            rd = None
            if src == "plain":  # a reading that is normative but not a rule: an unsupported clause with its reason
                rd = u
                u = {"kind": "unsupported", "s": u["s"], "lead": u.get("lead"), "reason": u.get("why") or "judgment_dependent",
                     "note": u.get("note") or u.get("standalone") or ""}
            elif reading:
                u2, rd = from_reading(u, cid) if isinstance(u, dict) else (None, None)
                if u2 is None:
                    res.append(("bad", None, None, [], [f"unit does not name a reading number r ({str(u)[:80]})"]))
                    continue
                used_r.add(id(rd))
                u = u2
            try:
                r = expand(u, ch, sents, full)
            except Exception as e:  # any other malformed field: a fixable error, never a crash
                r = ("bad", None, None, u.get("s", []) if isinstance(u, dict) else [],
                     [f"malformed unit: {type(e).__name__}: {e}"[:200]])
            if r is None:
                continue
            kind, rec, ca, used, pre = r
            if rec is not None and rd is not None:
                rec["_reading"] = rd
                if src == "unit":
                    rec["_unmapped"] = [str(x) for x in u.get("unmapped") or []]
                    rec["_mapping_note"] = u.get("mapping_note")
                    rec["_modal_check"] = modal_check(rec, sents)
            res.append((kind, rec, ca, used, pre + check(kind, rec, ca, env, full)))
        for r in readings.get(cid, []) if reading else []:  # readings the encoder skipped
            if id(r) not in used_r:
                res.append(("unencoded", None, None, r["s"], []))
        return res

    for rnd in range(cfg.get("repairs", 1)):
        bad = {}
        for c in work_enc:
            st = state[c["passage_id"]]
            ev = evaluate(c["passage_id"])
            n_units = len(st["units"])  # entries after these are not-a-rule readings and skipped readings
            fix = [i for i, r in enumerate(ev[:n_units]) if any(not is_vocab_error(e) for e in r[4])]
            if not st["parsed"] or fix:
                bad[c["passage_id"]] = (fix, ev)
        if not bad:
            break
        print(f"repair round {rnd + 1}: {len(bad)} of {len(work)} chunks have fixable errors")
        prompts = {}
        for cid, (fix, ev) in bad.items():
            st = state[cid]
            if not st["parsed"]:
                ask = 'Your answer was not valid JSON in the requested format. Answer again: {"units": [...], "skip": [...]}.'
            else:
                probs = [f"unit {k + 1} (cites {ev[i][3]}): {e}" for k, i in enumerate(fix)
                         for e in ev[i][4] if not is_vocab_error(e)][:30]
                ask = ("These units have problems:\n- " + "\n- ".join(probs) +
                       f"\nReturn corrected versions of exactly these {len(fix)} units, in the same order, as "
                       '{"units": [...], "skip": []}' + (" (keep each unit's r)" if reading else "") +
                       ". Give each symbol the number of arguments listed in the vocabulary.")
            prompts[cid] = msgs[cid] + [{"role": "assistant", "content": st["raw"]}, {"role": "user", "content": ask}]
        for cid, o in run(list(prompts), list(prompts.values())).items():
            new, skip = units_of(o)
            if new is None:
                continue
            st, fix = state[cid], bad[cid][0]
            if not st["parsed"]:
                st.update(units=new, parsed=True, skip=skip)
            else:
                for i, u in zip(fix, new):
                    st["units"][i] = u

    docs, log = assemble(work, {cid: evaluate(cid) for cid in state}, chunks)
    for did, doc in docs.items():
        if cfg.get("only_docs") and did not in cfg["only_docs"]:
            continue
        clean, meta = split_meta(doc)
        stem = out_dir / f"{STEMS[did]}_v06"
        stem.with_suffix(".json").write_text(json.dumps(clean, indent=1, ensure_ascii=False))
        stem.with_suffix(".meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    (out_dir / "extraction_log.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in log))
    (out_dir / "triage.jsonl").write_text("".join(
        json.dumps({"sid": s, "doc": sents[s]["doc"], "label": labels[s]}) + "\n" for c in todo for s in c["sentence_ids"]))
    summary(todo, labels, log, docs, time.time() - t0)
    print("usage: triage", triager.usage, *(["| read", reader.usage] if reading else []),
          "| encode" if reading else "| annotate", annotator.usage)


def assemble(work, evaluated, chunks):
    """Number the valid units into one v0.6 document per source; demote out-of-vocabulary units."""
    docs, log = {}, []
    for did in TITLES:
        src = json.loads(DOC_SOURCES[did].read_text())
        docs[did] = {"schema_version": "0.6", "document": src["document"], "environment": {"file": "../../schemas/data.json"},
                     "values": [], "counts_as": [], "norms": [], "unsupported_clauses": []}
    counters = {did: {"N": 0, "CA": 0, "U": 0} for did in TITLES}
    for c in work:
        did = c["doc"]
        cnt, doc = counters[did], docs[did]
        for kind, rec, ca, used, errs in evaluated.get(c["passage_id"], []):
            entry = {"passage": c["passage_id"], "sentences": used, "kind": kind, "errors": errs}
            if kind == "unencoded":  # a rule reading the encoder did not turn into any unit
                log.append(entry)
                continue
            if kind == "unsupported":
                entry["reason"] = rec["reason"]
            meta = {"_split": "dataset", "_passage": c["passage_id"], "_sentences": used}
            if rec is not None:  # reading-mode details travel with the record into the sidecar and the log
                for k in ("_reading", "_unmapped", "_mapping_note", "_modal_check"):
                    if k in rec:
                        meta[k] = rec.pop(k)
                        entry[k[1:]] = meta[k] if k != "_reading" else {x: meta[k].get(x) for x in ("kind", "action", "why")}
                deferred = rec.pop("_deferred", DEFERRED)
                if kind == "norm":
                    meta["_deferred"] = deferred
            vocab_errs = [e for e in errs if is_vocab_error(e)]
            if kind == "bad" or any("verbatim_text" in e for e in errs):
                entry["dropped"] = "no usable span"
            elif vocab_errs and kind != "unsupported" and len(vocab_errs) == len(errs):
                cnt["U"] += 1
                doc["unsupported_clauses"].append({"id": f"U{cnt['U']}", "source_span": rec["source_span"],
                                                   "reason": "outside_vocabulary",
                                                   "note": f"Needs symbols outside the fixed vocabulary: {'; '.join(vocab_errs)[:300]}",
                                                   **meta, "_attempt": rec})
                entry["demoted"] = f"U{cnt['U']}"
            elif errs:
                entry["dropped"] = "invalid annotation"
            elif kind == "unsupported":
                cnt["U"] += 1
                doc["unsupported_clauses"].append({**rec, "id": f"U{cnt['U']}", **meta})
                entry["id"] = f"U{cnt['U']}"
            else:
                cnt["N"] += 1
                nid = f"N{cnt['N']}"
                rec = {**rec, "id": nid, **meta}
                if kind == "constitutive":
                    cnt["CA"] += 1
                    caid = f"CA{cnt['CA']}"
                    rec["counts_as"] = {**rec["counts_as"], "counts_as_ids": [caid]}
                    doc["counts_as"].append({**copy.deepcopy(ca), "id": caid, **meta})
                doc["norms"].append(rec)
                entry["id"] = nid
            log.append(entry)
    return docs, log


def summary(todo, labels, log, docs, seconds):
    for did in TITLES:
        sids = [s for c in todo if c["doc"] == did for s in c["sentence_ids"]]
        if not sids:
            continue
        lab = collections.Counter(labels[s] for s in sids)
        ent = [e for e in log if e["passage"].startswith("cc_" if did == "claude_constitution" else "ms_")]
        out = collections.Counter("unencoded" if e["kind"] == "unencoded" else "dropped" if "dropped" in e else
                                  "demoted" if "demoted" in e else "kept" for e in ent)
        rule_sids = {s for s in sids if labels[s] == "N"}
        escaped = sum(1 for e in ent if e["kind"] == "unsupported" and set(e["sentences"]) & rule_sids)
        d = docs[did]
        print(f"{did}: sentences {dict(lab)} | units {dict(out)} | norms {len(d['norms'])}, counts_as {len(d['counts_as'])}, "
              f"unsupported {len(d['unsupported_clauses'])} | rule sentences annotated as unsupported: {escaped}")
        if any("reading" in e for e in ent):
            print(f"  readings: {dict(collections.Counter((e.get('reading') or {}).get('kind') for e in ent if 'reading' in e))}"
                  f" | units with unmapped parts: {sum(1 for e in ent if e.get('unmapped'))}"
                  f" | opposite-symbol mappings noted: {sum(1 for e in ent if e.get('mapping_note'))}"
                  f" | modal check: {dict(collections.Counter(e['modal_check'] for e in ent if e.get('modal_check')))}")
    print(f"done in {seconds / 60:.1f} min")


def split_meta(doc):
    """Move '_'-prefixed bookkeeping keys into a sidecar {id: {...}} so the document stays schema-valid."""
    clean, meta = copy.deepcopy(doc), {}
    for group in ("norms", "counts_as", "unsupported_clauses"):
        for r in clean[group]:
            m = {k[1:]: r.pop(k) for k in [k for k in r if k.startswith("_")]}
            if m:
                meta[r["id"]] = m
    return clean, meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--set", action="append", default=[])
    a = ap.parse_args()
    cfg = yaml.safe_load(Path(a.config).read_text())
    for kv in a.set:
        k, v = kv.split("=", 1)
        cfg[k] = yaml.safe_load(v)
    extract(cfg)


if __name__ == "__main__":
    main()
