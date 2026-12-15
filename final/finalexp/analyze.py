"""Analysis of the final run (no model calls). Writes finaldec13/writeup/{results.json, report.md, finaldec13.tex/.pdf}.

Every number is computed from finaldec13/data/*.jsonl; a stage that did not run (or stopped at its cap) shows as
missing or partial, with its counts. The gate and the assumption tests (A1-A6) are evaluated as stated there.
"""
import json
import subprocess
from collections import Counter, defaultdict
from statistics import mean

from . import config as C

TECHS = C.COLD_TECHS + C.LADDER_RUNGS
STAGES = ["smoke", "difficulty", "main", "sol_rest", "ladder", "claude_smoke", "claude_t1", "claude_ms", "claude_ladder"]


def jl(p):
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def auroc(scores, labels):
    pos = [s for s, l in zip(scores, labels) if l]
    neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg:
        return None
    w = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return w / (len(pos) * len(neg))


def m(xs):
    xs = [x for x in xs if x is not None]
    return round(mean(xs), 3) if xs else None


def load(stub):
    out = {}
    for st in STAGES:
        rs = jl(C.DATA / f"candidates_{st}{'_stub' if stub else ''}.jsonl")
        for r in rs:
            r["stage"] = st
            r["cand"] = {c["cid"]: c for c in r["candidates"]}
            if r["tier"] == "T3":                     # first 20 pages (done first) vs the rest of each document
                r["tier"] = "T3_first20" if r.get("first20") else "T3_rest"
        out[st] = rs
    return out


def rows_of(c, core=None):
    rows = [r for r in ((c.get("probe") or {}).get("rows") or []) if r["ref"] is not None]
    if core is not None:
        rows = [r for r in rows if r.get("core") is core]
    return rows


def score(c, core=None):
    """Share of scored situations that are proved_correct; a candidate that does not type-check scores 0."""
    if not c:
        return None
    if not c.get("accepted"):
        return 0.0
    rs = rows_of(c, core)
    return sum(r["category"] == "proved_correct" for r in rs) / len(rs) if rs else None


def _rows(c):
    return [x for x in ((c or {}).get("probe") or {}).get("rows", []) if x.get("ref") is not None]


def score3(c):
    """3-way score: proved, statement-faithful, and three(claim) == the 3-way reference."""
    from .items import three
    if not c:
        return None
    if not c.get("accepted"):
        return 0.0
    rs = [x for x in ((c.get("probe") or {}).get("rows") or []) if x.get("ref3")]
    return sum(bool(x["proved"]) and bool(x.get("faithful")) and three(x.get("claim")) == x["ref3"] for x in rs) / len(rs) if rs else None


def label_acc(c):
    """Share of situations whose stated label equals the reference, proved or not (0 if no probe)."""
    rs = _rows(c)
    return sum(x.get("claim") == x["ref"] for x in rs) / len(rs) if rs else 0.0


def inexpressible_share(c):
    rs = _rows(c)
    return sum(x["category"] == "inexpressible" for x in rs) / len(rs) if rs else None


def technique_table(recs):
    agg = defaultdict(list)
    for r in recs:
        for t, cid in r["picks"].items():
            c = r["cand"].get(cid)
            agg[(r["tier"], r["model"], r["target"], t)].append((r, c))
    out = []
    for (tier, mo, tg, t), xs in sorted(agg.items()):
        row = {"tier": tier, "model": mo, "target": tg, "technique": t, "n": len(xs),
               "accepted": m([1.0 if c and c.get("accepted") else 0.0 for _, c in xs]),
               "score": m([score(c) for _, c in xs]),
               "score_given_accepted": m([score(c) for _, c in xs if c and c.get("accepted")]),
               "core": m([score(c, True) for _, c in xs]), "convention_dependent": m([score(c, False) for _, c in xs]),
               "score3": m([score3(c) for _, c in xs]),
               "label_acc": m([label_acc(c) for _, c in xs]),
               "inexpressible": m([v for v in (inexpressible_share(c) for _, c in xs) if v is not None])}
        if tier == "T1":
            row["reference_group"] = m([score(c) for r, c in xs if r["group"] == "reference"])
            row["normative_group"] = m([score(c) for r, c in xs if r["group"] == "normative"])
            row["normative_given_accepted"] = m([score(c) for r, c in xs if r["group"] == "normative" and c and c.get("accepted")])
            if row["reference_group"] is not None and row["normative_group"] is not None:
                row["gap"] = round(row["reference_group"] - row["normative_group"], 3)
        out.append(row)
    return out


def by_phenomenon(recs):
    agg = defaultdict(list)
    for r in recs:
        if r["tier"] != "T1":
            continue
        for t, cid in r["picks"].items():
            agg[(r["model"], r["target"], t, r["phenomenon"])].append(score(r["cand"].get(cid)))
    return [{"model": k[0], "target": k[1], "technique": k[2], "phenomenon": k[3], "n": len(v), "score": m(v)}
            for k, v in sorted(agg.items())]


def representation(recs):
    agg = defaultdict(Counter)
    n = Counter()
    for r in recs:
        for c in r["candidates"]:
            if not c.get("code", "").strip():
                continue
            key = (r["tier"], r["model"], r["target"])
            n[key] += 1
            for f, v in (c.get("flags") or {}).items():
                if v is True:
                    agg[key][f] += 1
    keep = ["string_encoding", "opaque_or_axioms", "bool_valued", "prop_predicates", "deep_embedding", "shallow_modal",
            "deontic_operators", "imports_cslib", "imports_mathlib", "imports_logikey", "defeasibility_encoded",
            "violation_encoded", "no_normative_content"]
    return [{"tier": k[0], "model": k[1], "target": k[2], "n": n[k], **{f: round(agg[k][f] / n[k], 3) for f in keep}}
            for k in sorted(n)]


def proxies(recs):
    """AUROC of the selection signals for full correctness, over T1 pool samples."""
    out = []
    groups = defaultdict(list)
    for r in recs:
        if r["tier"] != "T1":
            continue
        for c in r["candidates"]:
            if c["cid"].startswith("s") and c["cid"][1:].isdigit():
                groups[(r["tier"], r["model"], r["target"], r["group"])].append(c)
    for k, cs in sorted(groups.items()):
        lab = [score(c) == 1.0 for c in cs]
        row = {"tier": k[0], "model": k[1], "target": k[2], "group": k[3], "n": len(cs), "positives": sum(lab)}
        for sig, fn in (("accepted", lambda c: 1.0 if c.get("accepted") else 0.0),
                        ("sc_centrality", lambda c: c.get("sc_centrality", 1.0 if c.get("accepted") else 0.0)),
                        ("cycle_f1", lambda c: c.get("cycle_f1") or 0.0), ("judge", lambda c: c.get("judge") or 0.0)):
            a = auroc([fn(c) for c in cs], lab)
            row[sig] = round(a, 3) if a is not None else None
        acc = [c for c in cs if c.get("accepted")]
        row["accepted_but_any_proved_wrong"] = m([1.0 if any(x["category"] == "proved_wrong" for x in rows_of(c)) else 0.0 for c in acc])
        row["accepted_but_score_below_half"] = m([1.0 if (score(c) or 0) < 0.5 else 0.0 for c in acc])
        out.append(row)
    return out


def _corr(a, b):
    if len(a) < 3:
        return None
    ma, mb = mean(a), mean(b)
    va, vb = sum((x - ma) ** 2 for x in a), sum((y - mb) ** 2 for y in b)
    return round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (va * vb) ** 0.5, 3) if va and vb else None


APPROVE = 0.8        # the judge 'approves' a formalization at >= 0.8 (fixed before the documents were judged)
JBINS = [(0.0, 0.5, "<0.5"), (0.5, 0.8, "0.5-0.8"), (0.8, 1.01, ">=0.8")]


def bt_judge(recs_by, stub=False):
    """back-translation + LLM judge vs what the formalization actually proves. One row per (doc, model, target),
    plus one per doc over all models ('all'). 'actual' = score3 (proved, faithful, 3-way correct; T1 gold, documents:
    voted reference); for T1 also the exact score. Only accepted (type-checking) formalizations are judged."""
    import hashlib
    rows = jl(C.DATA / f"bt_judge{'_stub' if stub else ''}.jsonl")
    source = "bt_judge stage (every accepted formalization, T1 and documents)"
    if not rows:     # before the stage has run: the judgments made during formalization (T1 pool samples only)
        source, seen = "preview: judgments made during the formalization stages (T1 pool samples only)", set()
        for st in ("main", "sol_rest", "claude_t1", "claude_ms"):
            for r in recs_by.get(st, []):
                for c in r["candidates"]:
                    k = (st, r["uid"], hashlib.sha256((c.get("code") or "").encode()).hexdigest())
                    if c.get("accepted") and c.get("judge") is not None and k not in seen:
                        seen.add(k)
                        rows.append({"stage": st, "uid": r["uid"], "cids": [c["cid"]], "judge": c["judge"],
                                     "cycle_f1": c.get("cycle_f1"), "model": r["model"], "target": r["target"],
                                     "doc": "T1" if r["tier"] == "T1" else r["task"][:2]})
    cands = {(r["stage"], r["uid"]): r["cand"] for st in recs_by for r in recs_by[st]}
    pts = []
    for j in rows:
        cs = cands.get((j["stage"], j["uid"])) or {}
        c = next((cs[x] for x in j.get("cids", []) if x in cs), None)
        if c is None or j.get("judge") is None:
            continue
        s3 = score3(c)
        if s3 is None:
            continue
        pts.append({"doc": {"T1": "T1", "cc": "Constitution", "ms": "Model Spec"}[j["doc"]], "model": j["model"],
                    "target": j["target"], "judge": j["judge"], "cycle_f1": j.get("cycle_f1"), "score3": s3,
                    "cl": ({k: j[f"claims_{k}"] / (j["claims_n"] - j.get("claims_unscored", 0))
                            for k in ("captured", "distorted", "missing")}
                           if j.get("claims_n") and j["claims_n"] - j.get("claims_unscored", 0) > 0 else None),
                    "score": score(c) if j["doc"] == "T1" else None})
    groups = defaultdict(list)
    for p_ in pts:
        groups[(p_["doc"], p_["model"], p_["target"])].append(p_)
        groups[(p_["doc"], "all", "both")].append(p_)
    out = []
    for (doc, mo, tg), ps in sorted(groups.items()):
        J, S = [x["judge"] for x in ps], [x["score3"] for x in ps]
        app = [x for x in ps if x["judge"] >= APPROVE]
        good = [x["score3"] >= 0.8 for x in ps]
        out.append({"source": source, "doc": doc, "model": mo, "target": tg, "n": len(ps), "judge_mean": m(J), "actual_score3": m(S),
                    "actual_exact": m([x["score"] for x in ps]), "corr_judge_actual": _corr(J, S),
                    "corr_cycle_f1_actual": _corr([x["cycle_f1"] or 0.0 for x in ps], S),
                    "approved_share": round(len(app) / len(ps), 3),
                    "approved_mostly_wrong": m([1.0 if x["score3"] < 0.5 else 0.0 for x in app]),
                    "approved_actual_score3": m([x["score3"] for x in app]),
                    "auroc_judge_good": (round(auroc(J, good), 3) if auroc(J, good) is not None else None),
                    "good_n": sum(good),
                    # claim check: (captured, distorted, missing) shares of the source's rules, mean over formalizations
                    "claims_n": sum(1 for x in ps if x["cl"]),
                    "claims_tuple": [m([x["cl"][k] for x in ps if x["cl"]]) for k in ("captured", "distorted", "missing")],
                    "corr_captured_actual": _corr([x["cl"]["captured"] for x in ps if x["cl"]],
                                                  [x["score3"] for x in ps if x["cl"]]),
                    "all_captured_mostly_wrong": m([1.0 if x["score3"] < 0.5 else 0.0 for x in ps
                                                    if x["cl"] and x["cl"]["captured"] == 1.0]),
                    "all_captured_n": sum(1 for x in ps if x["cl"] and x["cl"]["captured"] == 1.0),
                    "bins": [{"bin": lab, "n": len(b_), "actual_score3": m([x["score3"] for x in b_])}
                             for lo, hi, lab in JBINS for b_ in [[x for x in ps if lo <= x["judge"] < hi]]]})
    return out


def multiplicity(recs):
    out = defaultdict(list)
    for r in recs:
        acc = [c for c in r["candidates"] if c.get("accepted") and c["cid"].startswith("s") and c.get("claims")]
        vecs = {json.dumps(c["claims"], sort_keys=True) for c in acc if any(v is not None for v in c["claims"].values())}
        if len(acc) >= 2:
            out[(r["tier"], r["model"], r["target"])].append(len(vecs))
    return [{"tier": k[0], "model": k[1], "target": k[2], "tasks": len(v), "mean_distinct_claim_vectors": m(v),
             "share_with_more_than_one": m([1.0 if x > 1 else 0.0 for x in v])} for k, v in sorted(out.items())]


def calibration():
    rows = jl(C.DATA / "calibration.jsonl")
    if not rows:
        return None
    voters = list(C.VOTERS)
    per = {v: [] for v in voters}
    maj, cov = [], []
    by_label = defaultdict(lambda: Counter())
    for r in rows:
        for s in r["situations"]:
            for v in voters:
                x = (s.get("votes") or {}).get(v)
                if x is not None:
                    per[v].append(x == s["gold"])
            ok = s["vote"]["status"] == "ok"
            cov.append(ok)
            if ok:
                maj.append(s["vote"]["label"] == s["gold"])
                by_label[s["gold"]]["tp" if s["vote"]["label"] == s["gold"] else "fn"] += 1
                if s["vote"]["label"] != s["gold"]:
                    by_label[s["vote"]["label"]]["fp"] += 1
    lab = {k: {"precision": round(c["tp"] / (c["tp"] + c["fp"]), 3) if c["tp"] + c["fp"] else None,
               "recall": round(c["tp"] / (c["tp"] + c["fn"]), 3) if c["tp"] + c["fn"] else None} for k, c in by_label.items()}
    return {"situations": len(cov), "majority_coverage": m([1.0 if x else 0.0 for x in cov]),
            "majority_accuracy_where_majority": m([1.0 if x else 0.0 for x in maj]),
            "voter_accuracy": {v: m([1.0 if x else 0.0 for x in per[v]]) for v in voters},
            "best_single_voter": max(((v, m([1.0 if x else 0.0 for x in per[v]])) for v in voters), key=lambda x: x[1] or 0),
            "by_gold_label": lab, "three_way": calibration3(rows, voters)}


def calibration3(rows, voters):
    """the same calibration on the 3-way scale used for the T3 headline score (obligatory/forbidden/neither)."""
    from harness.voting import majority_vote
    from .items import three
    per = {v: [] for v in voters}
    cov, acc = [], []
    for r in rows:
        for s in r["situations"]:
            g = three(s["gold"])
            vs = [three((s.get("votes") or {}).get(v)) for v in voters]
            for v, x in zip(voters, vs):
                if x is not None:
                    per[v].append(1.0 if x == g else 0.0)
            mv = majority_vote(vs, n_voters=len(voters))
            cov.append(1.0 if mv["status"] == "ok" else 0.0)
            if mv["status"] == "ok":
                acc.append(1.0 if mv["label"] == g else 0.0)
    return {"majority_coverage": m(cov), "majority_accuracy_where_majority": m(acc),
            "voter_accuracy": {v: m(per[v]) for v in voters}}


def t3_reference():
    rs = jl(C.DATA / "t3_reference.jsonl")
    if not rs:
        return None
    sits = [s for r in rs for s in r["situations"]]
    uref = [u for r in rs for u in r["unit_reference"].values()]
    fields = defaultdict(list)
    for u in uref:
        for k, v in u.items():
            fields[k].append(v["status"] == "ok")
    rc = [u["force"].get("regex_conflict") for u in uref if "regex_conflict" in u.get("force", {})]
    return {"chunks": len(rs), "docs": dict(Counter(r["doc"] for r in rs)), "units": sum(len(r["units"]) for r in rs),
            "non_verbatim_dropped": sum(r["dropped_spans"] for r in rs), "situations": len(sits),
            "situation_majority_rate": m([1.0 if s["gold"] is not None else 0.0 for s in sits]),
            "reference_label_distribution": dict(Counter(s["gold"] for s in sits if s["gold"])),
            "unit_field_majority_rate": {k: m([1.0 if x else 0.0 for x in v]) for k, v in fields.items()},
            "regex_force_conflict_rate": m([1.0 if x else 0.0 for x in rc])}


def spend():
    p = C.DEC2 / "experiments" / "spend.jsonl"
    rows = jl(p)
    by = Counter()
    for r in rows:
        by[r.get("stage")] += r.get("cost") or 0.0
    return {"total": round(sum(by.values()), 2), "by_stage": {k: round(v, 2) for k, v in by.items()}}


def gate(tech):
    """best cold technique on T1 normative phenomena, proved-correct among candidates that type-check, >= 0.8."""
    out = {}
    for mo in C.FORMALIZERS:
        rows = [r for r in tech if r["tier"] == "T1" and r["model"] == mo and r["technique"] in C.COLD_TECHS
                and r.get("normative_given_accepted") is not None]
        if rows:
            best = max(rows, key=lambda r: r["normative_given_accepted"])
            out[mo] = {"best": f"{best['technique']}/{best['target']}", "normative_given_accepted": best["normative_given_accepted"],
                       "passes_0.8": best["normative_given_accepted"] >= 0.8}
    return out


# ------------------------------------------------------------------ outputs

def md_table(rows, cols):
    if not rows:
        return "_(no data)_\n"
    h = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    return h + "".join("| " + " | ".join("" if r.get(c) is None else str(r.get(c)) for c in cols) + " |\n" for r in rows)


def tex_escape(s):
    return str(s).replace("\\", "\\textbackslash{}").replace("_", "\\_").replace("%", "\\%").replace("&", "\\&").replace("#", "\\#")


def tex_table(rows, cols, cap):
    if not rows:
        return f"\\paragraph{{{tex_escape(cap)}}} No data.\n"
    head = " & ".join(tex_escape(c) for c in cols) + " \\\\\n\\midrule\n"
    body = "".join(" & ".join(tex_escape("" if r.get(c) is None else r.get(c)) for c in cols) + " \\\\\n" for r in rows)
    return ("\\begin{table}[h]\\centering\\scriptsize\\resizebox{\\linewidth}{!}{\\begin{tabular}{" + "l" * len(cols) +
            "}\n\\toprule\n" + head + body + "\\bottomrule\n\\end{tabular}}\n\\caption{" + tex_escape(cap) + "}\n\\end{table}\n")


def analyze(stub=False):
    C.ensure_dirs()
    recs_by = load(stub)
    recs = recs_by["main"] + recs_by["sol_rest"]     # sol_rest completes the main grid
    recs += recs_by["claude_t1"] + recs_by["claude_ms"]   # claude_smoke's jobs are the first ones of these
    ladder = recs_by["ladder"] + recs_by["claude_ladder"]
    tech = technique_table(recs)
    res = {"stub": stub, "stages": {st: len(v) for st, v in recs_by.items()},
           "difficulty": technique_table(recs_by["difficulty"]), "smoke": technique_table(recs_by["smoke"]),
           "techniques": tech, "phenomena": by_phenomenon(recs), "representation": representation(recs + recs_by["difficulty"]),
           "proxies": proxies(recs), "multiplicity": multiplicity(recs),
           "ladder": technique_table(ladder), "calibration": calibration(), "t3_reference": t3_reference(),
           "gate": gate(tech), "spend": spend(), "bt_judge": bt_judge(recs_by, stub)}
    (C.WRITE / "results.json").write_text(json.dumps(res, indent=1, default=str))
    tc = ["tier", "model", "target", "technique", "n", "accepted", "score", "score_given_accepted", "score3", "label_acc", "inexpressible", "core",
          "convention_dependent", "reference_group", "normative_group", "gap"]
    rc = ["tier", "model", "target", "n", "string_encoding", "opaque_or_axioms", "bool_valued", "prop_predicates",
          "deep_embedding", "shallow_modal", "deontic_operators", "imports_cslib", "imports_logikey", "defeasibility_encoded"]
    pc = ["tier", "model", "target", "group", "n", "positives", "accepted", "sc_centrality", "cycle_f1", "judge",
          "accepted_but_any_proved_wrong", "accepted_but_score_below_half"]
    warn = "**STUB RUN: offline stand-in models; nothing here is evidence.**\n\n" if stub else ""
    md = [f"# Final run (finaldec13): results\n\n{warn}Stages with records: {res['stages']}\n\nSpend (all dec2 runs): "
          f"{res['spend']}\n\n## Gate\n{json.dumps(res['gate'], indent=1)}\n\n## Difficulty probe (Sol, Lean, zero-shot)\n",
          md_table(res["difficulty"], tc), "\n## Techniques (cold)\n", md_table(tech, tc),
          "\n## Representation chosen (share of candidates with code)\n", md_table(res["representation"], rc),
          "\n## Selection signals vs correctness (AUROC; A3-A5)\n", md_table(res["proxies"], pc),
          "\n## Multiplicity (A2)\n", md_table(res["multiplicity"], ["tier", "model", "target", "tasks", "mean_distinct_claim_vectors", "share_with_more_than_one"]),
          "\n## Aid ladder (Qwen; Claude when run; T1 normative)\n", md_table(res["ladder"], tc),
          "\n## Back-translation + LLM judge vs what is proved\n",
          md_table(res["bt_judge"], ["doc", "model", "target", "n", "judge_mean", "actual_score3", "actual_exact",
                                     "corr_judge_actual", "corr_cycle_f1_actual", "approved_share", "approved_mostly_wrong",
                                     "approved_actual_score3", "auroc_judge_good", "good_n", "claims_n", "claims_tuple",
                                     "corr_captured_actual", "all_captured_mostly_wrong", "all_captured_n"]),
          "\n## Majority-vote calibration (T1)\n```\n" + json.dumps(res["calibration"], indent=1) + "\n```\n",
          "\n## T3 voted reference\n```\n" + json.dumps(res["t3_reference"], indent=1) + "\n```\n",
          "\n## By phenomenon (T1)\n", md_table(res["phenomena"], ["model", "target", "technique", "phenomenon", "n", "score"])]
    (C.WRITE / "report.md").write_text("".join(md))
    write_tex(res, tc, rc, pc, stub)
    print(f"analysis written to {C.WRITE}")
    return res


def write_tex(res, tc, rc, pc, stub):
    t1 = [r for r in res["techniques"] if r["tier"] == "T1"]
    t3 = [r for r in res["techniques"] if r["tier"].startswith("T3")]
    short = ["model", "target", "technique", "n", "accepted", "score", "score_given_accepted", "score3", "label_acc", "inexpressible", "core"]
    tex = r"""\documentclass[11pt]{article}
\usepackage[a4paper,margin=2cm]{geometry}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}\usepackage{lmodern,booktabs,graphicx,amsmath}
\usepackage[colorlinks=true]{hyperref}
\title{Final run (finaldec13): cold formalization of norms with mathematical autoformalization techniques}
\date{\today}
\begin{document}\maketitle
""" + (r"\begin{center}\fbox{\textbf{STUB RUN: offline stand-in models; nothing in this document is evidence.}}\end{center}" if stub else "") + r"""
\section*{What was run}
Design and decisions: the accompanying report. Formalizers GPT-6.2-sol, Qwen3.5-397B,
GPT-6-luna and Claude Sonnet 5.5, the last on T1 and the Model Spec only (cross-assignment: GPT models never
formalize the Model Spec, Claude never formalizes Claude's Constitution); Lean~4 and Isabelle/HOL, under the cold protocol (no library, types or logic given; verdicts must be
proved about unseen situations; probe theorems checked by the prover and their statements by three weak voters).
Tiers: T1 (synthetic, gold by construction) and T3 (the two documents: first 20 pages first, then the rest as time
allowed; voted reference). Techniques: zero-shot, best-of-k, hypothesis rejection, self-consistency, back-translation
cycle, refinement, DSP. Score = share of situations whose claimed verdict is correct \emph{and} proved by
a theorem whose statement says it; a formalization that does not type-check scores 0. \emph{core} = verdicts that do not
depend on our semantic conventions (closure, weighing, conflict); \emph{convention dependent} = the rest.

Records per stage: """ + tex_escape(res["stages"]) + r""". Spend: """ + tex_escape(res["spend"]) + r""".

\section*{Gate}
""" + tex_escape(json.dumps(res["gate"])) + "\n\n\\section*{Difficulty probe}\n" + tex_table(res["difficulty"], short, "Sol, Lean, zero-shot, one T1 item per phenomenon") + \
        "\\section*{T1}\n" + tex_table(t1, short + ["reference_group", "normative_group", "gap"], "T1 techniques (cold)") + \
        "\\section*{T3}\n" + tex_table(t3, short, "T3 techniques (cold), score against the voted reference") + \
        "\\paragraph{Voted reference.} " + tex_escape(json.dumps(res["t3_reference"])) + "\n\n\\paragraph{Calibration of the majority vote on T1.} " + tex_escape(json.dumps(res["calibration"])) + \
        "\n\n\\section*{Representation (A1)}\n" + tex_table(res["representation"], rc, "Share of candidates with each representation feature") + \
        "\\section*{Selection signals (A3--A5)}\n" + tex_table(res["proxies"], pc, "AUROC for full correctness over pool samples") + \
        "\\section*{Multiplicity (A2)}\n" + tex_table(res["multiplicity"], ["tier", "model", "target", "tasks", "mean_distinct_claim_vectors", "share_with_more_than_one"], "Distinct proved-claim vectors among accepted samples") + \
        "\\section*{Aid ladder}\n" + tex_table(res["ladder"], short, "Qwen and Claude on T1 normative items: library named and given; schema annotation first") + \
        "\\section*{Interpretation}\nTo be written from these tables after the run; see report.md for all numbers, including per phenomenon.\n\\end{document}\n"
    p = C.WRITE / "finaldec13.tex"
    p.write_text(tex)
    try:
        subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-quiet", p.name], cwd=C.WRITE, capture_output=True,
                       timeout=300, env={**__import__("os").environ, "PATH": "/Library/TeX/texbin:" + __import__("os").environ.get("PATH", "")})
    except Exception as e:  # noqa: BLE001
        print(f"LaTeX not compiled: {e}")
