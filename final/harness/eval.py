"""Semantic evaluation through informalization.

  1. claims     family-1 claim lister (weaker sibling) lists the normative statements of each source section,
                once per document per pipeline, from the source text only (never sees a formalization).
  2. informal   family-2 informalizer back-translates the theory, chunked at top-level declarations (phi-4 has a
                16k context), then the chunks are joined in order.
  3. score      family-3 judge marks each claim captured / distorted / missing in the back-translation.
  4. support    family-3 judge lists back-translated rules the source does not support.
  5. db_support family-3 judge checks S2 database entries against the source.
All prompts, raw answers and parse failures are kept (eval.jsonl + blobs + failures).
"""
import json
import re

from . import prompts as P
from . import source
from .metrics import coverage, fidelity


def parse_json(text):
    t = text.strip()
    m = re.search(r"```(?:json)?\s*\n(.*?)```", t, flags=re.S)
    if m:
        t = m.group(1)
    a, b = t.find("{"), t.rfind("}")
    if a < 0 or b < 0:
        raise ValueError("no JSON object found")
    return json.loads(t[a:b + 1])


def _json_call(client, log, msgs, tag, meta):
    text, rec = client.call(msgs, tag=tag, json_mode=True, meta=meta)
    try:
        return parse_json(text), rec
    except Exception as e:
        log.fail("parse_fail", {"tag": tag, "role": client.role, "model": client.model, "call_id": rec["call_id"],
                                "error": f"{type(e).__name__}: {e}", "text_blob": rec.get("text_blob"), **meta})
        return None, rec


def claims(clients, log, doc):
    """[{id, text, section}] for one document (cached per run directory)."""
    path = log.dir / f"claims_{doc}.json"
    if path.exists():
        return json.loads(path.read_text())
    out = []
    for si, (title, text) in enumerate(source.sections(doc)):
        msgs = P.render("claims", doc_title=P.DOC_TITLES[doc], title=title, text=text)
        d, rec = _json_call(clients["claim_lister"], log, msgs, f"claims:{doc}:{si}", {"doc": doc, "section": title})
        for j, c in enumerate((d or {}).get("claims", [])):
            out.append({"id": f"{doc}.s{si:02d}.c{j + 1}", "text": c.get("text", ""), "section": title})
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    log.eval.append({"stage": "claims", "doc": doc, "n": len(out), "model": clients["claim_lister"].model})
    return out


def chunks(code, target, max_chars=12000):
    """Split at top-level declarations, packing up to max_chars per chunk."""
    starts = r"^(?:theorem|lemma|def|abbrev|structure|inductive|axiom|instance|namespace|section|definition|" \
             r"fun|primrec|datatype|record|consts|axiomatization|locale|typedecl|type_synonym|abbreviation|class|" \
             r"open|variable|end|/-|\(\*|text)\b"
    idx = [m.start() for m in re.finditer(starts, code, flags=re.M)] or [0]
    if idx[0] != 0:
        idx = [0] + idx
    pieces = [code[a:b] for a, b in zip(idx, idx[1:] + [len(code)])]
    out, cur = [], ""
    for p in pieces:
        if cur and len(cur) + len(p) > max_chars:
            out.append(cur)
            cur = ""
        while len(p) > max_chars:  # a single oversized declaration
            out.append(p[:max_chars])
            p = p[max_chars:]
        cur += p
    if cur.strip():
        out.append(cur)
    return out


def informalize(clients, log, code, target, art_id, max_chars=12000):
    parts = chunks(code, target, max_chars)
    texts = []
    for i, ch in enumerate(parts, 1):
        msgs = P.render("backtranslate", part=i, parts=len(parts), target_name=P.TARGET[target]["target_name"],
                        fence=P.TARGET[target]["fence"], code=ch)
        t, rec = clients["informalizer"].call(msgs, tag=f"informalize:{art_id}:{i}", meta={"artifact": art_id})
        texts.append(t if t else f"[part {i}: informalizer returned nothing ({rec['status']})]")
    bt = "\n\n".join(texts)
    log.eval.append({"stage": "informalize", "artifact": art_id, "chunks": len(parts), "blob": log.blobs.put(bt)})
    return bt


def score(clients, log, doc, cl, bt, art_id, claim_set):
    out = []
    by_sec = {}
    for c in cl:
        by_sec.setdefault(c["section"], []).append(c)
    for title, cs in by_sec.items():
        listing = "\n".join(f"{c['id']}: {c['text']}" for c in cs)
        msgs = P.render("score", doc_title=P.DOC_TITLES[doc], title=title, claims=listing, backtranslation=bt)
        d, rec = _json_call(clients["judge"], log, msgs, f"score:{art_id}:{doc}:{claim_set}",
                            {"artifact": art_id, "doc": doc, "claim_set": claim_set, "section": title})
        got = {v.get("id"): v for v in (d or {}).get("verdicts", [])}
        for c in cs:
            v = got.get(c["id"])
            out.append({"id": c["id"], "verdict": v.get("verdict") if v else "unscored",
                        "note": v.get("note") if v else None})
    return out


def support(clients, log, doc, text, bt, art_id):
    msgs = P.render("support", doc_title=P.DOC_TITLES[doc], scope="first 20 pages", text=text, backtranslation=bt)
    d, rec = _json_call(clients["judge"], log, msgs, f"support:{art_id}:{doc}", {"artifact": art_id, "doc": doc})
    return d or {"n_rules": None, "unsupported": None, "parse_failed": True}


def evaluate(clients, log, code, target, art_id, segs, claim_sets, docs=("cc", "ms")):
    """Full semantic evaluation of one artifact. claim_sets: {name: {doc: claims}} (own pipeline + others)."""
    bt = informalize(clients, log, code, target, art_id)
    res = {"artifact": art_id, "backtranslation_blob": log.blobs.put(bt), "docs": {}}
    for doc in docs:
        sup = support(clients, log, doc, segs[doc], bt, art_id)
        per = {}
        for cs_name, cs in claim_sets.items():
            if doc not in cs:
                continue
            v = score(clients, log, doc, cs[doc], bt, art_id, cs_name)
            per[cs_name] = {"coverage": coverage([x for x in v if x["verdict"] != "unscored"]),
                            "unscored": sum(1 for x in v if x["verdict"] == "unscored"), "verdicts": v}
        own = per.get("own", next(iter(per.values())))
        res["docs"][doc] = {"support": sup, "claims": per, "fidelity": fidelity(own["coverage"], sup)}
    fs = [d["fidelity"] for d in res["docs"].values() if d["fidelity"] is not None]
    res["fidelity"] = sum(fs) / len(fs) if fs else None
    log.eval.append({"stage": "evaluate", **{k: v for k, v in res.items() if k != "docs"},
                     "docs": {d: {"fidelity": x["fidelity"], "support_n": x["support"].get("n_rules"),
                                  "unsupported": len(x["support"].get("unsupported") or []),
                                  "coverage": {k: c["coverage"] for k, c in x["claims"].items()}}
                              for d, x in res["docs"].items()}})
    return res


def db_support(clients, log, db, segs, art_id, batch=40, docs=("cc", "ms")):
    """Judge S2 database entries against the source (entries are found as dicts carrying a 'cc'/'ms' marker)."""
    entries = list(iter_entries(db))
    res = {}
    for doc in docs:
        es = [e for e in entries if doc_of(e) == doc]
        verdicts = []
        for b in range(0, len(es), batch):
            part = es[b:b + batch]
            msgs = P.render("db_support", doc_title=P.DOC_TITLES[doc], text=segs[doc],
                            entries=json.dumps(part, ensure_ascii=False, indent=1))
            d, _ = _json_call(clients["judge"], log, msgs, f"db_support:{art_id}:{doc}:{b}", {"artifact": art_id, "doc": doc})
            got = {v.get("index"): v.get("verdict") for v in (d or {}).get("verdicts", [])}
            verdicts += [got.get(i, "unscored") for i in range(len(part))]
        quotes_found = sum(1 for e in es if quote_in_source(e, segs[doc]))
        res[doc] = {"entries": len(es), "verdicts": {v: verdicts.count(v) for v in set(verdicts)},
                    "quote_verbatim_rate": quotes_found / len(es) if es else None}
    res["unattributed_entries"] = sum(1 for e in entries if doc_of(e) is None)
    res["total_entries"] = len(entries)
    log.eval.append({"stage": "db_support", "artifact": art_id, **res})
    return res


def iter_entries(x):
    """Yield leaf-level entry dicts: dicts that carry a document marker, else dicts in lists."""
    if isinstance(x, dict):
        if doc_of(x) is not None and any(isinstance(v, str) and len(v) > 20 for v in x.values()):
            yield x
            return
        for v in x.values():
            yield from iter_entries(v)
    elif isinstance(x, list):
        for v in x:
            yield from iter_entries(v)


def doc_of(e):
    for k in ("document", "doc", "source_document", "source_doc", "doc_id"):
        v = e.get(k) if isinstance(e, dict) else None
        if isinstance(v, str):
            v = v.lower()
            if v in ("cc",) or "claude" in v or "constitution" in v:
                return "cc"
            if v in ("ms",) or "model spec" in v or "openai" in v or "model_spec" in v:
                return "ms"
    src = e.get("source") if isinstance(e, dict) else None
    if isinstance(src, dict):
        return doc_of(src)
    return None


def _norm(s):
    return re.sub(r"[\s’'“”\"`*_]+", " ", s.lower()).strip()


def quote_in_source(e, text):
    qs = []
    for k, v in (e.items() if isinstance(e, dict) else []):
        if isinstance(v, str) and any(t in k.lower() for t in ("quote", "verbatim", "source_text", "evidence")):
            qs.append(v)
        if isinstance(v, dict):
            qs += [w for kk, w in v.items() if isinstance(w, str) and any(t in kk.lower() for t in ("quote", "verbatim", "text"))]
    t = _norm(text)
    return any(len(q) > 10 and _norm(q)[:200] in t for q in qs)
