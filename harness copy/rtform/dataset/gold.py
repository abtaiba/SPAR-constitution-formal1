"""Gold pilot: stratified sample -> reviewer model (OpenAI) -> human decision -> final gold files.

  python -m rtform.dataset.gold sample   [--per-doc 40 --fewshot 5]
  python -m rtform.dataset.gold review   configs/review.yaml
  (edit dataset/review/review_sheet.csv: fill 'final_decision' with accept / edit / reject)
  python -m rtform.dataset.gold finalize [--trust-reviewer]

The reviewer may only use the fixed vocabulary; its corrected annotations are re-validated before use.
"""
import argparse
import csv
import json
import random
from pathlib import Path

import yaml

from .. import paths
from ..env import describe_slice, env_slice, load_env, vocabulary_text
from ..models import Cache, make_llm
from ..prompts import extract_json, render
from ..validate import validate

OUT = paths.DATASET / "out"
REVIEW = paths.DATASET / "review"
DOCS = {"claude_constitution": "claude", "openai_model_spec": "model_spec"}
TITLES = {"claude_constitution": "Claude's Constitution", "openai_model_spec": "the OpenAI Model Spec"}


def stratum(n):
    g = n.get("guard", {"must_hold": [], "must_not_hold": []})
    shape = ("exception" if any(x["origin"] == "exception" for x in g["must_not_hold"]) else
             "override" if n.get("overrides") else "conditional" if g["must_hold"] else "unconditional")
    return (n["type"], shape if n["type"] in ("obligation", "prohibition", "permission") else "constitutive")


def sample(per_doc=40, fewshot=5, seed=0):
    rng = random.Random(seed)
    REVIEW.mkdir(parents=True, exist_ok=True)
    for did, stem in DOCS.items():
        src = OUT / f"{stem}_v06.json"  # the extracted dataset
        if not src.exists():
            print(f"skip {did}: run extraction first ({src} missing)")
            continue
        doc = json.loads(src.read_text())
        meta = json.loads(src.with_suffix(".meta.json").read_text()) if src.with_suffix(".meta.json").exists() else {}
        strata = {}
        for n in doc["norms"]:
            strata.setdefault(stratum(n), []).append(n)
        for v in strata.values():
            rng.shuffle(v)
        picked = []
        while len(picked) < per_doc + fewshot and any(strata.values()):  # round-robin over strata = balanced sample
            for k in sorted(strata):
                if strata[k] and len(picked) < per_doc + fewshot:
                    picked.append(strata[k].pop())
        ids = {n["id"] for n in picked}
        ca_ids = {c for n in picked for c in n.get("counts_as", {}).get("counts_as_ids", [])}
        draft = {**doc, "norms": picked, "counts_as": [c for c in doc["counts_as"] if c["id"] in ca_ids],
                 "unsupported_clauses": doc["unsupported_clauses"][: max(5, per_doc // 8)]}
        dmeta = {}
        for i, n in enumerate(picked):
            dmeta[n["id"]] = {**meta.get(n["id"], {}), "split": "fewshot" if i >= per_doc else "gold"}
        for c in draft["counts_as"]:
            owner = next(n for n in picked if c["id"] in n.get("counts_as", {}).get("counts_as_ids", []))
            dmeta[c["id"]] = {**meta.get(c["id"], {}), "split": dmeta[owner["id"]]["split"]}
        (REVIEW / f"{stem}_v06_gold_draft.json").write_text(json.dumps(draft, indent=1, ensure_ascii=False))
        (REVIEW / f"{stem}_v06_gold_draft.meta.json").write_text(json.dumps(dmeta, indent=1, ensure_ascii=False))
        print(f"{did}: {len(picked)} norms sampled ({len(ids)} ids) across {len(strata)} strata")


def passage_text(pid):
    for l in (paths.DATASET / "passages.jsonl").read_text().splitlines():
        p = json.loads(l)
        if p["passage_id"] == pid:
            return p["text"]
    return None


def review(cfg, responder=None):
    env = load_env()
    llm = make_llm(cfg["model"], cache=Cache(cfg.get("cache", REVIEW / "review_cache.sqlite")), responder=responder)
    rows, prompts = [], []
    for did, stem in DOCS.items():
        f = REVIEW / f"{stem}_v06_gold_draft.json"
        if not f.exists():
            continue
        doc = json.loads(f.read_text())
        meta = json.loads(f.with_suffix(".meta.json").read_text())
        vocab = vocabulary_text(env, did)
        for kind, group in (("norm", "norms"), ("counts_as", "counts_as")):
            for r in doc[group]:
                sp = r["source_span"]
                ctx = passage_text(meta.get(r["id"], {}).get("passage")) or sp["verbatim_text"]
                loc = f"page {sp['page_start']}" if "page_start" in sp else f"line {sp.get('line_start', '?')}"
                prompts.append(render("review", doc_title=TITLES[did], location=loc, context=ctx,
                                      record=json.dumps(r, indent=1, ensure_ascii=False),
                                      glossary=describe_slice(env_slice(r, env)), vocabulary=vocab))
                rows.append({"item_id": f"{'cc' if did == 'claude_constitution' else 'ms'}_{r['id']}", "doc": did, "kind": kind,
                             "id": r["id"], "split": meta.get(r["id"], {}).get("split", "gold"), "record": r})
    print(f"reviewing {len(rows)} annotations with {cfg['model'].get('provider')}:{cfg['model'].get('model')}")
    outs = llm.generate(prompts, max_new_tokens=cfg.get("max_new_tokens", 2500))
    with open(REVIEW / "reviews.jsonl", "w") as f:
        for row, o in zip(rows, outs):
            j = extract_json(o) or {}
            corr = j.get("corrected_record") if isinstance(j, dict) else None
            corr_errs = validate(corr, row["kind"], env) if isinstance(corr, dict) else None
            row.update(verdict=j.get("verdict", "unparsed") if isinstance(j, dict) else "unparsed",
                       issues=j.get("issues", []) if isinstance(j, dict) else [], confidence=j.get("confidence") if isinstance(j, dict) else None,
                       corrected_record=corr, corrected_valid=(corr_errs == [] if corr_errs is not None else None),
                       corrected_errors=corr_errs, raw=o)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    write_sheet(rows)
    print(f"usage {llm.usage}")
    print(f"verdicts: { {v: sum(r['verdict'] == v for r in rows) for v in {r['verdict'] for r in rows}} }")


def compact_guard(r):
    g = r.get("guard")
    if not g:
        return ""
    return "; ".join([f"IF {json.dumps(x['formula'])}" for x in g["must_hold"]] +
                     [f"UNLESS {json.dumps(x['formula'])}" if x["origin"] == "exception" else f"IF NOT {json.dumps(x['formula'])}"
                      for x in g["must_not_hold"]])


def write_sheet(rows):
    cols = ["item_id", "split", "kind", "verbatim_text", "standalone", "type", "action", "guard", "reviewer_verdict",
            "reviewer_confidence", "reviewer_issues", "corrected_valid", "final_decision", "human_notes"]
    with open(REVIEW / "review_sheet.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            rec = r["record"]
            w.writerow({"item_id": r["item_id"], "split": r["split"], "kind": r["kind"],
                        "verbatim_text": rec["source_span"]["verbatim_text"], "standalone": rec.get("standalone", ""),
                        "type": rec.get("type", "counts_as"), "action": rec.get("action", ""), "guard": compact_guard(rec),
                        "reviewer_verdict": r["verdict"], "reviewer_confidence": r["confidence"],
                        "reviewer_issues": " | ".join(f"{i.get('field')}: {i.get('problem')} -> {i.get('fix')}" for i in r["issues"] if isinstance(i, dict)),
                        "corrected_valid": r["corrected_valid"], "final_decision": "", "human_notes": ""})
    print(f"wrote {REVIEW / 'review_sheet.csv'}: fill the final_decision column (accept / edit / reject)")


def finalize(trust_reviewer=False):
    """Apply decisions. 'edit' uses dataset/review/edits/<item_id>.json if present, else the reviewer's valid correction."""
    env = load_env()
    reviews = {json.loads(l)["item_id"]: json.loads(l) for l in (REVIEW / "reviews.jsonl").read_text().splitlines()}
    decisions = {r["item_id"]: (r["final_decision"].strip().lower() or (reviews[r["item_id"]]["verdict"] if trust_reviewer else ""))
                 for r in csv.DictReader(open(REVIEW / "review_sheet.csv"))}
    undecided = [k for k, v in decisions.items() if v not in ("accept", "edit", "reject")]
    if undecided:
        print(f"{len(undecided)} items have no decision (e.g. {undecided[:5]}); they are left out. Use --trust-reviewer to "
              "fall back on the reviewer's verdict.")
    for did, stem in DOCS.items():
        f = REVIEW / f"{stem}_v06_gold_draft.json"
        if not f.exists():
            continue
        doc, meta = json.loads(f.read_text()), json.loads(f.with_suffix(".meta.json").read_text())
        tag = "cc" if did == "claude_constitution" else "ms"
        for group, kind in (("norms", "norm"), ("counts_as", "counts_as")):
            kept = []
            for r in doc[group]:
                iid = f"{tag}_{r['id']}"
                d = decisions.get(iid)
                if d == "accept":
                    kept.append(r)
                elif d == "edit":
                    manual = REVIEW / "edits" / f"{iid}.json"
                    new = json.loads(manual.read_text()) if manual.exists() else reviews[iid].get("corrected_record")
                    errs = validate(new, kind, env) if isinstance(new, dict) else ["no corrected annotation"]
                    if errs:
                        print(f"{iid}: edit rejected ({errs[:2]}); write a fixed annotation to {manual}")
                        continue
                    kept.append({**new, "id": r["id"], "source_span": new.get("source_span", r["source_span"])})
                    meta.setdefault(r["id"], {})["edited"] = True
            doc[group] = kept
        live_ca = {c["id"] for c in doc["counts_as"]}
        doc["norms"] = [n for n in doc["norms"] if "counts_as" not in n or set(n["counts_as"].get("counts_as_ids", [])) <= live_ca]
        out = OUT / f"{stem}_v06_gold.json"
        out.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
        out.with_suffix(".meta.json").write_text(json.dumps({k: v for k, v in meta.items()
                                                             if k in {x["id"] for g in ("norms", "counts_as") for x in doc[g]}}, indent=1))
        print(f"{out}: {len(doc['norms'])} norms, {len(doc['counts_as'])} counts-as")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--per-doc", type=int, default=40)
    s.add_argument("--fewshot", type=int, default=5)
    s.add_argument("--seed", type=int, default=0)
    r = sub.add_parser("review")
    r.add_argument("config")
    f = sub.add_parser("finalize")
    f.add_argument("--trust-reviewer", action="store_true")
    a = ap.parse_args()
    if a.cmd == "sample":
        sample(a.per_doc, a.fewshot, a.seed)
    elif a.cmd == "review":
        review(yaml.safe_load(Path(a.config).read_text()))
    else:
        finalize(a.trust_reviewer)


if __name__ == "__main__":
    main()
