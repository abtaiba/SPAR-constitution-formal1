"""Small end-to-end experiment through OpenRouter, from the terminal, with each document kept fully separate.

    cd harness
    .venv/bin/python small_experiment.py --run small_or_v3 --fresh     # asks for the OpenRouter key (hidden input)

For each document (Claude's Constitution = cc, OpenAI Model Spec = ms) it builds an isolated workspace under
runs/<run>/<cc|ms>/ with the document's own vocabulary, data, caches and results, and runs:

  1  vocabulary   the document's own symbols from schemas/data.json (its 'docs' tags, closed under unfoldings,
                  preconditions and effects) -> vocab.json
  2  slice        the first --pages pages of the Constitution's body (pages 4-23 by default); the same amount of
                  text from the start of the Model Spec -> sentences.jsonl, passages.jsonl
  3  extract      triage + annotation (configs/or_extract.yaml), with answers constrained by a JSON Schema built
                  from the document's vocabulary -> dataset/out/<doc>_v06.json (the dataset)
  4  oracle       every rule and definition is compiled deterministically and checked in Lean and Isabelle; those
                  that pass (with a nonvacuity witness) form the experiment set; --items of them are chosen,
                  spread evenly through the slice, plus compiled examples from v6/examples for the few-shot condition
  5  experiment   the round trip (configs/or_pilot.yaml): formalize, check, back-translate, compare with the source
  6  summary      runs/<run>/summary.md, one table per document and prover (never pooled)

There is no gold set or review: references are the document's own sentences, and the 'oracle' condition compiles the
extracted (unreviewed) annotation. Every step runs with RTFORM_ENV and RTFORM_DATASET pointing into that document's
workspace. The key is passed to subprocesses only through their environment; it is never written, logged or printed.
Every model response is cached, so re-running continues where it stopped (--from-step skips finished steps).
"""
import argparse
import collections
import csv
import getpass
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HARNESS = Path(__file__).resolve().parent
sys.path.insert(0, str(HARNESS))
from rtform import paths  # noqa: E402
from rtform.dataset import segment  # noqa: E402
from rtform.env import name_of  # noqa: E402
from check_environment import atoms_of, load_sources, norm  # noqa: E402

DOCS = {"cc": ("claude_constitution", "claude"), "ms": ("openai_model_spec", "model_spec")}
EXAMPLES = {"cc": paths.V6 / "examples" / "claude_norms_v0.6.json", "ms": paths.V6 / "examples" / "model_spec_norms_v0.6.json"}
FIRST_BODY_PAGE = 4  # the Constitution's body starts at 'Overview' on page 4
PY = sys.executable


# ---------------------------------------------------------------- step 1: the document's own vocabulary

def split_vocabulary(env, doc):
    """The symbols tagged for `doc`, closed under unfoldings, preconditions and effects; constraints, due steps
    and states restricted to them."""
    facts = {n for n, f in env["facts"].items() if doc in f.get("docs", [])}
    actions = {n for n, a in env["actions"].items() if doc in a.get("docs", [])}
    todo = list(facts)
    for a in actions:
        for p in env["actions"][a].get("preconditions", []):
            todo += [name_of(x) for x in atoms_of(p["formula"])]
        todo += [name_of(e["atom"]) for e in env["actions"][a].get("effects", [])]
    while todo:
        n = todo.pop()
        if n not in env["facts"]:
            continue
        facts.add(n)
        u = env["facts"][n].get("unfolding")
        for x in atoms_of(u["grounds"]) if u else []:
            if name_of(x) not in facts:
                todo.append(name_of(x))

    def inside(formula):
        return all(name_of(x) in facts for x in atoms_of(formula))

    out = {k: v for k, v in env.items() if k not in ("facts", "actions", "state_constraints", "due_steps", "states")}
    out["sources"] = [s for s in env["sources"] if s["doc_id"] == doc]
    out["facts"] = {n: f for n, f in env["facts"].items() if n in facts}
    out["actions"] = {n: a for n, a in env["actions"].items() if n in actions}
    out["state_constraints"] = [c for c in env["state_constraints"] if inside(c["formula"])]
    out["due_steps"] = [d for d in env["due_steps"] if d.get("doc", doc) == doc and d["action"] in actions
                        and inside(d["trigger"])]
    keep_d = {d["id"] for d in out["due_steps"]}
    out["states"] = [{**s, "facts": {a: v for a, v in s["facts"].items() if name_of(a) in facts},
                      "due_here": [d for d in s.get("due_here", []) if d in keep_d]}
                     for s in env["states"] if s.get("doc", doc) == doc]
    return out


# ---------------------------------------------------------------- step 2: the slice

def slice_documents(pages):
    """{'cc': sentences, 'ms': sentences}: the Constitution's first `pages` body pages, and the same number of
    characters from the start of the Model Spec."""
    cc = [s for s in segment.segment_pdf(paths.PDF) if FIRST_BODY_PAGE <= s["page_start"] < FIRST_BODY_PAGE + pages]
    budget, ms, total = sum(len(s["raw"]) for s in cc), [], 0
    for s in segment.segment_md(paths.MD):
        if total >= budget:
            break
        ms.append(s)
        total += len(s["raw"])
    return {"cc": cc, "ms": ms}


# ---------------------------------------------------------------- step 4: oracle and item selection

def oracle_check(items, env, targets):
    """{item_id: {target: status}} after compiling each item deterministically and checking it in each prover."""
    from rtform import check
    from rtform.oracle import OracleError, compile_record
    states = {s["id"]: s for s in env["states"]}
    res, code = {}, {}
    for it in items:
        try:
            out = compile_record(it["record"], it["kind"], it["name"], env, states)
        except OracleError as e:
            res[it["item_id"]] = {t: f"oracle_error: {e}"[:120] for t in targets}
            continue
        if not out["witness"]["found"]:
            res[it["item_id"]] = {t: "no_witness" for t in targets}
            continue
        code[it["item_id"]] = out
        res[it["item_id"]] = {}
        if "lean" in targets:
            res[it["item_id"]]["lean"] = check.check_lean(out["lean"])["status"]
    if "isabelle" in targets and code:
        sess = {f"Oracle_{i}": iid for i, iid in enumerate(code)}
        for name, r in check.check_isabelle_batch([(n, code[iid]["isabelle"]) for n, iid in sess.items()]).items():
            res[sess[name]]["isabelle"] = r["status"]
    return res


def spread(xs, n):
    """n elements of xs, evenly spaced from first to last."""
    if len(xs) <= n:
        return list(xs)
    return [xs[round(i * (len(xs) - 1) / max(1, n - 1))] for i in range(n)]


# ---------------------------------------------------------------- running steps

class Runner:
    def __init__(self, a, key):
        self.a, self.key = a, key
        self.root = HARNESS / "runs" / a.run
        self.t0 = time.time()

    def ws(self, tag):
        return self.root / tag

    def env(self, tag):
        e = dict(os.environ, RTFORM_ENV=str(self.ws(tag) / "vocab.json"), RTFORM_DATASET=str(self.ws(tag) / "dataset"))
        if self.key:
            e["OPENROUTER_API_KEY"] = self.key
        return e

    def sh(self, tag, *cmd):
        print("  $", " ".join(str(c) for c in cmd), flush=True)
        r = subprocess.run([str(c) for c in cmd], cwd=HARNESS, env=self.env(tag))
        if r.returncode:
            sys.exit(f"step failed for {tag} (exit {r.returncode}); fix the cause and re-run with --from-step")

    def step(self, n, title):
        on = self.a.from_step <= n <= self.a.until_step
        if on:
            print(f"\n=== {n}. {title}  [{time.strftime('%H:%M:%S')}, {(time.time() - self.t0) / 60:.1f} min elapsed] ===",
                  flush=True)
        return on


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--key", help="OpenRouter key (otherwise OPENROUTER_API_KEY, otherwise a hidden prompt); "
                                  "a key given here is saved in your shell history")
    ap.add_argument("--docs", default="cc,ms", help="cc, ms or both (default)")
    ap.add_argument("--pages", type=int, default=20, help="Constitution body pages (default 20)")
    ap.add_argument("--items", type=int, default=20, help="experiment items per document (default 20)")
    ap.add_argument("--fewshot", type=int, default=2, help="compiled examples per document for direct_fewshot")
    ap.add_argument("--no-isabelle", action="store_true", help="check with Lean only (faster)")
    ap.add_argument("--run", default="small_or_v3", help="workspace name under runs/ (default small_or_v3)")
    ap.add_argument("--from-step", type=int, default=1)
    ap.add_argument("--until-step", type=int, default=6)
    ap.add_argument("--fresh", action="store_true", help="delete this run's workspace first")
    a = ap.parse_args()
    tags = [t.strip() for t in a.docs.split(",") if t.strip()]
    assert set(tags) <= set(DOCS), f"--docs takes cc and/or ms, not {a.docs}"
    targets = ["lean"] if a.no_isabelle else ["lean", "isabelle"]

    needs_key = any(a.from_step <= s <= a.until_step for s in (3, 5))  # only extraction and the experiment call models
    key = a.key or os.environ.get("OPENROUTER_API_KEY")
    if a.key:
        print("note: a key passed with --key is stored in your shell history; next time let the script ask for it.")
    if needs_key and not key:
        key = getpass.getpass("OpenRouter API key (input hidden): ").strip()
    if needs_key and not key:
        sys.exit("no key given")

    run = Runner(a, key)
    if a.fresh and run.root.exists():
        shutil.rmtree(run.root)
    for t in tags:
        (run.ws(t) / "dataset").mkdir(parents=True, exist_ok=True)

    # 0. preflight
    missing = [b for b in ("lean", "pdftotext", "pdftohtml") if not shutil.which(b)]
    if "isabelle" in targets:
        from rtform.check import isabelle_bin
        if not isabelle_bin():
            missing.append("isabelle (or pass --no-isabelle)")
    if missing:
        sys.exit(f"not available: {missing}")
    if needs_key:
        os.environ["OPENROUTER_API_KEY"] = key  # for the model check in this process only
        from rtform.models import check_available
        import yaml
        for c in ("or_extract", "or_pilot"):
            check_available(yaml.safe_load((HARNESS / "configs" / f"{c}.yaml").read_text()))
        print(f"preflight: lean{', isabelle' if 'isabelle' in targets else ''}, poppler and every configured "
              "OpenRouter model are available")

    if run.step(1, "vocabulary: one per document"):
        env = json.loads((paths.SCHEMAS / "data.json").read_text())
        for t in tags:
            v = split_vocabulary(env, DOCS[t][0])
            (run.ws(t) / "vocab.json").write_text(json.dumps(v, indent=1, ensure_ascii=False))
            print(f"  {t}: {len(v['facts'])} facts, {len(v['actions'])} actions, {len(v['state_constraints'])} state "
                  f"constraints, {len(v['due_steps'])} due steps, {len(v['states'])} states -> {run.ws(t) / 'vocab.json'}")

    if run.step(2, f"slice: {a.pages} Constitution pages and the same amount of Model Spec text"):
        sources = load_sources(str(paths.PDF), str(paths.MD))
        for t, sents in slice_documents(a.pages).items():
            if t not in tags:
                continue
            sents, chunks = segment.finish(sents, t, 1800)
            bad = [s["sid"] for s in sents if s["raw"] not in sources[DOCS[t][0]][0]]
            if bad:
                sys.exit(f"{t}: sentences not verbatim in the source: {bad[:5]}")
            write_jsonl(run.ws(t) / "dataset" / "sentences.jsonl", sents)
            write_jsonl(run.ws(t) / "dataset" / "passages.jsonl", chunks)
            loc = (f"pages {sents[0]['page_start']}-{sents[-1]['page_end']}" if t == "cc"
                   else f"lines {sents[0]['line_start']}-{sents[-1]['line_end']}")
            print(f"  {t}: {len(sents)} sentences, {sum(len(s['raw']) for s in sents)} characters, {len(chunks)} chunks ({loc})")

    if run.step(3, "extract: triage, then annotation (structured outputs)"):
        for t in tags:
            out = run.ws(t) / "dataset" / "out"
            run.sh(t, PY, "-m", "rtform.dataset.extract", "configs/or_extract.yaml",
                   "--set", f"only_docs={json.dumps([DOCS[t][0]])}", "--set", f"dataset_dir={run.ws(t) / 'dataset'}",
                   "--set", f"out_dir={out}", "--set", f"cache={out / 'extract_cache.sqlite'}")
            data = out / f"{DOCS[t][1]}_v06.json"  # point the header at the document's own vocabulary
            d = json.loads(data.read_text())
            d["environment"] = {"file": str(run.ws(t) / "vocab.json")}
            data.write_text(json.dumps(d, indent=1, ensure_ascii=False))

    if run.step(4, f"oracle: compile and check every annotation ({', '.join(targets)}); choose {a.items} items"):
        from rtform.items import load_items
        for t in tags:
            env = json.loads((run.ws(t) / "vocab.json").read_text())
            items = load_items(run.ws(t) / "dataset" / "out" / f"{DOCS[t][1]}_v06.json")
            res = oracle_check(items, env, targets)
            ok = [it for it in items if all(res[it["item_id"]].get(x) == "ok" for x in targets)]
            chosen = spread(ok, a.items)
            examples = [dict(it, split="fewshot") for it in load_items(EXAMPLES[t]) if it["kind"] == "norm"]
            ex_res = oracle_check(examples, env, ["lean"])
            fewshot = [it for it in examples if ex_res[it["item_id"]].get("lean") == "ok"][:a.fewshot]
            for it in fewshot:
                it["item_id"] = it["name"] = f"example_{it['item_id']}"  # never mixed up with dataset items
            write_jsonl(run.ws(t) / "items.jsonl", [dict(it, split="dataset") for it in chosen] + fewshot)
            (run.ws(t) / "oracle.json").write_text(json.dumps(res, indent=1))
            print(f"  {t}: {len(items)} rules and definitions; oracle passes in {', '.join(targets)}: {len(ok)}; "
                  f"chosen: {len(chosen)}; few-shot examples: {len(fewshot)}")

    if run.step(5, "experiment: formalize, check, back-translate, compare"):
        for t in tags:
            run.sh(t, PY, "-m", "rtform.cli", "run", "configs/or_pilot.yaml",
                   "--stages", "formalise,backtranslate,compare,report",
                   "--set", f"items={json.dumps([str(run.ws(t) / 'items.jsonl')])}",
                   "--set", f"runs_dir={run.ws(t) / 'runs'}", "--set", "run_id=pilot",
                   "--set", f"targets={json.dumps(targets)}")

    if run.step(6, "summary: one table per document"):
        md = summary(run, tags, targets)
        (run.root / "summary.md").write_text(md)
        print(md)
        print(f"written to {run.root / 'summary.md'}")
    print(f"\nfinished in {(time.time() - run.t0) / 60:.1f} min")


# ---------------------------------------------------------------- step 6: summary

def mean(xs):
    xs = [float(x) for x in xs if x not in ("", None, "None")]
    return f"{sum(xs) / len(xs):.2f}" if xs else "-"


def summary(run, tags, targets):
    md = [f"# Small OpenRouter experiment ({run.a.run})", "",
          "Each document is a separate case with its own vocabulary; nothing below is pooled across documents.",
          "No gold review: references are the source sentences; the oracle compiles the extracted annotation.", ""]
    for t in tags:
        doc, stem = DOCS[t]
        out = run.ws(t) / "dataset" / "out"
        md += [f"## {'Claude' + chr(8217) + 's Constitution' if t == 'cc' else 'OpenAI Model Spec'}", ""]
        if (out / "triage.jsonl").exists():
            tri = [json.loads(l) for l in (out / "triage.jsonl").read_text().splitlines()]
            lab = collections.Counter(x["label"] for x in tri)
            rule_sids = {x["sid"] for x in tri if x["label"] == "N"}
            log = [json.loads(l) for l in (out / "extraction_log.jsonl").read_text().splitlines()]
            fate = collections.Counter("dropped" if "dropped" in e else "demoted" if "demoted" in e else "kept"
                                       for e in log if e["kind"] != "unencoded")
            escaped = sum(1 for e in log if e["kind"] == "unsupported" and set(e["sentences"]) & rule_sids)
            data = json.loads((out / f"{stem}_v06.json").read_text())
            reasons = collections.Counter(u["reason"] for u in data["unsupported_clauses"])
            md += ["| data | value |", "|---|---|",
                   f"| sentences by triage label | {dict(sorted(lab.items()))} |",
                   f"| units kept / demoted / dropped | {fate['kept']} / {fate['demoted']} / {fate['dropped']} |",
                   f"| dataset: rules and definitions, counts-as, unsupported | {len(data['norms'])}, "
                   f"{len(data['counts_as'])}, {len(data['unsupported_clauses'])} |",
                   f"| rule sentences annotated as unsupported | {escaped} of {len(rule_sids)} |",
                   f"| unsupported reasons | {dict(reasons.most_common())} |"]
            if any("reading" in e for e in log):
                md += [f"| readings by kind | {dict(collections.Counter((e.get('reading') or {}).get('kind') for e in log if 'reading' in e))} |",
                       f"| rule readings not encoded | {sum(e['kind'] == 'unencoded' for e in log)} |",
                       f"| units with unmapped conditions | {sum(1 for e in log if e.get('unmapped'))} |",
                       f"| opposite-symbol mappings | {sum(1 for e in log if e.get('mapping_note'))} |",
                       f"| modal check (agree / disagree / none) | "
                       + " / ".join(str(sum(e.get('modal_check') == k for e in log)) for k in ("agree", "disagree", "no_modal"))
                       + " |"]
            orc = run.ws(t) / "oracle.json"
            if orc.exists():
                res = json.loads(orc.read_text())
                for x in targets:
                    md.append(f"| oracle compiles in {x} | {sum(r.get(x) == 'ok' for r in res.values())} of {len(res)} |")
            md.append("")
        res = run.ws(t) / "runs" / "pilot" / "results.csv"
        if res.exists():
            rows = list(csv.DictReader(open(res)))
            md += ["| condition | prover | n | compiles with its theorem | slot match | critical error | lexical F1 |",
                   "|---|---|---|---|---|---|---|"]
            for cond, target in sorted({(r["cond"], r["target"]) for r in rows}):
                rs = [r for r in rows if (r["cond"], r["target"]) == (cond, target)]
                crit = [1.0 if str(r["judge_critical_error"]).lower() in ("true", "1", "1.0") else 0.0
                        for r in rs if r["judge_critical_error"] not in ("", None)]
                good = sum(r["status"] == "ok" and str(r["has_witness"]).lower() == "true" for r in rs)
                md.append(f"| {cond} | {target} | {len(rs)} | {good / len(rs):.0%} | "
                          f"{mean(r['judge_slot_match'] for r in rs)} | {mean(crit)} | {mean(r['lexical_f1'] for r in rs)} |")
            md += ["", f"Full report: {run.ws(t) / 'runs' / 'pilot' / 'report.md'}", ""]
    return "\n".join(md) + "\n"


if __name__ == "__main__":
    main()
