"""Aggregate candidate files into results.csv (one row per candidate) and report.md (tables by condition)."""
import csv
import statistics

COLS = ["item_id", "doc", "kind", "type", "target", "cond", "status", "has_witness", "iterations",
        "parsimony_offvocab", "ref_symbol_coverage", "lexical_f1", "nli_bidirectional", "nli_ref_entails_cand",
        "nli_cand_entails_ref", "embed_cosine", "judge_slot_match", "judge_slot_missing", "judge_critical_error",
        "hedging", "backtranslation", "reference"]

SUMMARY = [("n", None), ("compile ok", "ok"), ("witness", "has_witness"), ("iters", "iterations"),
           ("off-vocab", "parsimony_offvocab"), ("lexF1", "lexical_f1"), ("NLI both", "nli_bidirectional"),
           ("embed", "embed_cosine"), ("slot match", "judge_slot_match"), ("critical err", "judge_critical_error")]


def rows_of(run):
    out = []
    for c in run.all_cands():
        it = run.by_id[c["item_id"]]
        s = c.get("scores", {})
        ck = c.get("check") or {}
        out.append({"item_id": c["item_id"], "doc": it["doc"], "kind": it["kind"], "type": it["record"].get("type", "counts_as"),
                    "target": c["target"], "cond": c["cond"], "status": ck.get("status"),
                    "has_witness": ck.get("has_witness", (c.get("witness") or {}).get("found")),
                    "iterations": c.get("iterations", 0),
                    "parsimony_offvocab": (c.get("soft") or {}).get("parsimony_offvocab"),
                    "ref_symbol_coverage": (c.get("soft") or {}).get("ref_symbol_coverage"),
                    **{k: s.get(k) for k in COLS if k in s}, "backtranslation": c.get("backtranslation"), "reference": it["reference"]})
    return out


def mean(xs):
    xs = [float(x) for x in xs if x is not None]
    return statistics.mean(xs) if xs else None


def fmt(x):
    return "–" if x is None else f"{x:.2f}"


def table(rows, keys):
    groups = {}
    for r in rows:
        groups.setdefault(tuple(r[k] for k in keys), []).append(r)
    head = "| " + " | ".join(keys + [h for h, _ in SUMMARY]) + " |"
    sep = "|" + "---|" * (len(keys) + len(SUMMARY))
    lines = [head, sep]
    order = {"oracle": 0, "direct": 1, "direct_fewshot": 2, "schema": 3, "direct_refine": 4, "schema_refine": 5}
    for g in sorted(groups, key=lambda g: tuple((order.get(x, 9), str(x)) for x in g)):
        rs = groups[g]
        cells = []
        for h, k in SUMMARY:
            if k is None:
                cells.append(str(len(rs)))
            elif k == "ok":
                cells.append(fmt(sum(r["status"] == "ok" for r in rs) / len(rs)))
            else:
                cells.append(fmt(mean(rs_k for rs_k in (r.get(k) for r in rs))))
        lines.append("| " + " | ".join(list(map(str, g)) + cells) + " |")
    return "\n".join(lines)


def write_report(run):
    rows = rows_of(run)
    with open(run.dir / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    main = [r for r in rows if not r["cond"].startswith("mut_")]
    muts = [r for r in rows if r["cond"].startswith("mut_") or r["cond"] == "oracle"]
    ok = [r for r in main if r["status"] == "ok"]
    md = [f"# Round-trip results: {run.cfg['run_id']}", "",
          f"{len(run.items)} items, {len(rows)} candidates. Scores compare the back-translation with the reference sentence.", "",
          "## By target and condition (all candidates)", "", table(main, ["target", "cond"]), "",
          "## Only candidates that compiled", "", table(ok, ["target", "cond"]), "",
          "## By document", "", table(main, ["doc", "cond"]), "",
          "## Mutation controls (should score below oracle)", "", table(muts, ["target", "cond"]), "",
          "Columns: compile ok = share passing the prover with no banned constructs; witness = nonvacuity theorem present; "
          "off-vocab = share of declared names outside the shared vocabulary; NLI both = min of the two entailment "
          "directions; slot match = share of reference slots the judge marks as matched; critical err = wrong force, "
          "dropped/inverted exception or wrong bearer."]
    (run.dir / "report.md").write_text("\n".join(md) + "\n")
    run.log(f"wrote {run.dir / 'report.md'} and results.csv")
