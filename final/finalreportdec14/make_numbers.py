"""Every number, table and figure of the final report, computed from the stored run data (no model calls).

    python make_numbers.py [DATA_ROOT]        DATA_ROOT defaults to ../finaldec13 (the folder holding data/, writeup/)

Writes generated/numbers.tex (macros), generated/tab_*.tex and generated/fig_*.tex (plain TikZ; no pgfplots).
Re-run it after new stages finish; the report then picks up the new results. Cells with no data yet are omitted from
tables and figures, and the macros they would feed print as a grey 'pending' mark.

Conventions (stated in the report, Section 3):
  * scoring scale: 3-way (obligatory / forbidden / neither) on every tier, against T1 gold or the voted reference;
  * a cell is (tier, formalizer, prover); its unit of resampling is the item (a T1 item or a document chunk);
  * "pooled" = the seven cold techniques' picks for an item, each weighted equally;
  * 95% intervals: percentile cluster bootstrap over items, 2,000 resamples, seed 13.
"""
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else (HERE.parent / "finaldec13")
D, W, G = ROOT / "data", ROOT / "writeup", HERE / "generated"
G.mkdir(exist_ok=True)
B, SEED = 2000, 13
TECHS = ["zero_shot", "bok", "hyprej", "sc", "cycle", "refine", "dsp"]
TNAME = {"zero_shot": "zero-shot", "bok": "best-of-3", "hyprej": "hyp.\\ rejection", "sc": "self-consistency",
         "cycle": "back-transl.\\ cycle", "refine": "refinement", "dsp": "draft-then-formalize"}
MNAME = {"sol": "GPT-6.2-sol", "qwen": "Qwen3.5-397B", "luna": "GPT-6-luna", "claude": "Claude Sonnet 5.5"}
MORDER = ["sol", "claude", "luna", "qwen"]
DOCS = [("T1", "T1 (synthetic)"), ("cc", "Claude's Constitution"), ("ms", "OpenAI Model Spec")]
PNAME = {"lean": "Lean", "isabelle": "Isabelle"}
CATS = ["nocompile", "inexpressible", "unproved", "unfaithful", "wrong", "correct"]
CATNAME = {"nocompile": "does not type-check", "inexpressible": "declared inexpressible", "unproved": "verdict not proved",
           "unfaithful": "proved, statement unfaithful", "wrong": "proved, wrong verdict", "correct": "proved, right verdict"}
# Ordinal one-hue ramp (dataviz reference palette, blue, light steps 250..700; validated --ordinal on the light surface)
RAMP = {"nocompile": "84b9f3", "inexpressible": "6aabf1", "unproved": "338ced", "unfaithful": "2370cd",
        "wrong": "1757ac", "correct": "0e3d7e"}
INK, INK2, GRID, ACC = "1f1f1f", "5f5f5f", "e7e7e7", "257de0"


def jl(p):
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def three(x):
    if x in ("permitted", "undetermined", "weighed_permitted"):
        return "neither"
    if x in ("obligatory", "weighed_obligatory"):
        return "obligatory"
    return "forbidden" if x == "forbidden" else None


# ------------------------------------------------------------------ data

def load():
    refs = {}
    for t in jl(D / "t1_tasks.jsonl"):
        refs[t["id"]] = {s["sid"]: s.get("gold3") for s in t["situations"]}
    for r in jl(D / "t3_reference.jsonl"):
        refs[r["id"]] = {s["sid"]: s.get("gold3") for s in r["situations"]}
    recs = []
    for st in ("main", "sol_rest", "claude_t1", "claude_ms"):
        for r in jl(D / f"candidates_{st}.jsonl"):
            r["stage"], r["doc"] = st, "T1" if r["tier"] == "T1" else r["task"][:2]
            recs.append(r)
    lad = []
    for st in ("ladder", "claude_ladder", "ladder_docs"):
        for r in jl(D / f"candidates_{st}.jsonl"):
            r["stage"], r["doc"] = st, "T1" if r["tier"] == "T1" else r["task"][:2]
            lad.append(r)
    return refs, recs, lad


def outcomes(c, ref):
    """Per scored situation (3-way reference present): (category, knows, proves)."""
    sids = [s for s, g in ref.items() if g]
    if not c or not c.get("accepted"):
        return [("nocompile", 0, 0) for _ in sids]
    rows = {x["sid"]: x for x in ((c.get("probe") or {}).get("rows") or [])}
    out = []
    for s in sids:
        x, g = rows.get(s), ref[s]
        if x is None:
            out.append(("unproved", 0, 0))
            continue
        k = int(three(x.get("claim")) == g)
        if x.get("category") == "inexpressible":
            cat = "inexpressible"
        elif x.get("proved") and x.get("faithful"):
            cat = "correct" if k else "wrong"
        elif x.get("proved"):
            cat = "unfaithful"
        else:
            cat = "unproved"
        out.append((cat, k, int(cat == "correct")))
    return out


def pick(r, t):
    return {c["cid"]: c for c in r["candidates"]}.get(r["picks"].get(t))


# ------------------------------------------------------------------ bootstrap

def boot(units, stat, b=B, seed=SEED):
    """units: list of per-item records; stat: list -> float|None. Returns (point, lo, hi)."""
    pt = stat(units)
    if pt is None or len(units) < 2:
        return pt, None, None
    rng, vals = random.Random(seed), []
    for _ in range(b):
        v = stat([units[rng.randrange(len(units))] for _ in units])
        if v is not None:
            vals.append(v)
    vals.sort()
    return pt, vals[int(0.025 * len(vals))], vals[min(len(vals) - 1, int(0.975 * len(vals)))]


def ratio(num, den):
    return lambda us: (sum(u[num] for u in us) / sum(u[den] for u in us)) if sum(u[den] for u in us) else None


# ------------------------------------------------------------------ cells: (compiles, knows, proves) and the funnel

def cells(refs, recs):
    """{(doc, model, target): [item units]}; an item unit pools the seven techniques' picks."""
    out = defaultdict(list)
    for r in recs:
        ref = refs.get(r["task"]) or {}
        u = Counter()
        for t in TECHS:
            if t not in r["picks"]:
                continue
            c = pick(r, t)
            o = outcomes(c, ref)
            u["picks"] += 1
            u["compiled"] += int(bool(c and c.get("accepted")))
            for cat, k, p in o:
                u["sit"] += 1
                u[cat] += 1
                if cat != "nocompile":
                    u["sit_c"] += 1
                    u["knows_c"] += k
                    u["proves_c"] += p
                u["proves_all"] += p
        if u["sit"]:
            u["task"] = r["task"]
            out[(r["doc"], r["model"], r["target"])].append(u)
    return out


def triple(units):
    return {"C": boot(units, ratio("compiled", "picks")), "K": boot(units, ratio("knows_c", "sit_c")),
            "P": boot(units, ratio("proves_c", "sit_c")), "Pall": boot(units, ratio("proves_all", "sit")),
            "n": len(units), "funnel": {k: sum(u[k] for u in units) / sum(u["sit"] for u in units) for k in CATS}}


# ------------------------------------------------------------------ technique effects (paired, vs zero-shot)

def tech_effects(refs, recs):
    """Per doc and technique: mean over (item, model, prover) units of score3(t) - score3(zero-shot), clustered by item."""
    out = {}
    for doc, _ in DOCS:
        by_task = defaultdict(list)
        for r in recs:
            if r["doc"] != doc or "zero_shot" not in r["picks"]:
                continue
            ref = refs.get(r["task"]) or {}
            def sc(c):
                o = outcomes(c, ref)
                return sum(p for _, _, p in o) / len(o) if o else None
            z = sc(pick(r, "zero_shot"))
            if z is None:
                continue
            by_task[r["task"]].append({t: (sc(pick(r, t)) - z) if t in r["picks"] else None for t in TECHS[1:]})
        tasks = list(by_task.values())
        for t in TECHS[1:]:
            def st(ts, t=t):
                xs = [d[t] for group in ts for d in group if d[t] is not None]
                return sum(xs) / len(xs) if xs else None
            if tasks:
                out[(doc, t)] = (*boot(tasks, st), sum(1 for g in tasks for d in g if d[t] is not None), len(tasks))
    return out


# ------------------------------------------------------------------ A6: normative vs reference phenomena (T1)

def phen_gap(refs, recs):
    out = {}
    for m in MORDER:
        units = []
        for r in recs:
            if r["doc"] != "T1" or r["model"] != m:
                continue
            ref = refs.get(r["task"]) or {}
            vals = [sum(p for _, _, p in o) / len(o) for t in TECHS if t in r["picks"]
                    for o in [outcomes(pick(r, t), ref)] if o]
            if vals:
                units.append({"task": r["task"], "group": r["group"], "s": sum(vals) / len(vals)})
        by = defaultdict(list)
        for u in units:
            by[u["task"]].append(u)
        tasks = list(by.values())
        def gap(ts):
            n = [u["s"] for g in ts for u in g if u["group"] == "normative"]
            rf = [u["s"] for g in ts for u in g if u["group"] == "reference"]
            return (sum(rf) / len(rf) - sum(n) / len(n)) if n and rf else None
        def mean_of(grp):
            return lambda ts: (lambda xs: sum(xs) / len(xs) if xs else None)([u["s"] for g in ts for u in g if u["group"] == grp])
        if tasks:
            out[m] = {"ref": boot(tasks, mean_of("reference")), "norm": boot(tasks, mean_of("normative")),
                      "gap": boot(tasks, gap)}
    return out


def phen_gap_docs(refs, recs):
    """A6 on the real documents: proved-and-right share for situations about 'reference' units (plain or merely
    conditional) vs 'normative' units (exceptions, priorities, repair, graded force, judgment, ...), with the units'
    groups from the t3_tags stage (2-of-3 voter majority). Pooled over techniques; resampled over chunks."""
    tags = {}
    for r in jl(D / "t3_tags.jsonl"):
        for uid, u in r["units"].items():
            tags[uid] = u.get("group")
    if not tags:
        return {}
    unit_of = {r["id"]: {s["sid"]: s["unit"] for s in r["situations"]} for r in jl(D / "t3_reference.jsonl")}
    shares = Counter(g for g in tags.values() if g)
    out = {"units": dict(shares)}
    for m in MORDER:
        for doc in ("cc", "ms"):
            per = defaultdict(list)
            for r in recs:
                if r["doc"] != doc or r["model"] != m:
                    continue
                ref = refs.get(r["task"]) or {}
                sids = [x for x, g in ref.items() if g]
                for t in TECHS:
                    if t not in r["picks"]:
                        continue
                    for sid, (_, _, p) in zip(sids, outcomes(pick(r, t), ref)):
                        g = tags.get(unit_of.get(r["task"], {}).get(sid))
                        if g:
                            per[r["task"]].append((g, p))
            tasks = [v for v in per.values() if v]
            if not tasks:
                continue
            def mean_of(grp):
                return lambda ts: (lambda xs: sum(xs) / len(xs) if xs else None)([p for v in ts for g, p in v if g == grp])
            def gap(ts):
                a, b = mean_of("reference")(ts), mean_of("normative")(ts)
                return a - b if a is not None and b is not None else None
            out[(doc, m)] = {"ref": boot(tasks, mean_of("reference")), "norm": boot(tasks, mean_of("normative")),
                             "gap": boot(tasks, gap)}
    return out


def doc_multiplicity(recs):
    """Share of (chunk, formalizer, prover) jobs in which two of the three samples prove different 3-way verdicts
    for the same situation."""
    out = {}
    for r in recs:
        if r["doc"] == "T1":
            continue
        per = defaultdict(set)
        for c in r["candidates"]:
            if not c["cid"].startswith("s"):
                continue
            for x in (c.get("probe") or {}).get("rows") or []:
                if x.get("proved") and x.get("faithful") and three(x.get("claim")):
                    per[x["sid"]].add(three(x["claim"]))
        k = (r["doc"], r["model"])
        n, d = out.get(k, (0, 0))
        out[k] = (n + any(len(v) > 1 for v in per.values()), d + 1)
    return out


# ------------------------------------------------------------------ A5: back-translation judge vs what is proved

def judge(refs, recs):
    rows = jl(D / "bt_judge.jsonl")
    source = "stage"
    cand = {(r["stage"], r["uid"]): ({c["cid"]: c for c in r["candidates"]}, r) for r in recs}
    pts = []
    if not rows:
        source, seen = "preview", set()
        for r in recs:
            for c in r["candidates"]:
                k = (r["uid"], c.get("code"))
                if c.get("accepted") and c.get("judge") is not None and k not in seen:
                    seen.add(k)
                    rows.append({"stage": r["stage"], "uid": r["uid"], "cids": [c["cid"]], "judge": c["judge"]})
    for j in rows:
        cs, r = cand.get((j["stage"], j["uid"]), ({}, None))
        c = next((cs[x] for x in j.get("cids", []) if x in cs), None)
        if c is None or j.get("judge") is None:
            continue
        o = outcomes(c, refs.get(r["task"]) or {})
        if not o:
            continue
        cl = None
        if j.get("claims_n") and j["claims_n"] - j.get("claims_unscored", 0) > 0:
            n = j["claims_n"] - j.get("claims_unscored", 0)
            cl = tuple(j[f"claims_{k}"] / n for k in ("captured", "distorted", "missing"))
        pts.append({"task": r["task"], "doc": r["doc"], "model": r["model"], "judge": j["judge"],
                    "actual": sum(p for _, _, p in o) / len(o), "claims": cl})
    out = {"source": source}
    for doc, _ in DOCS:
        ps = [p for p in pts if p["doc"] == doc]
        if not ps:
            continue
        by = defaultdict(list)
        for p in ps:
            by[p["task"]].append(p)
        tasks = list(by.values())
        flat = lambda ts: [p for g in ts for p in g]
        def band(lo, hi):
            return lambda ts: (lambda xs: sum(xs) / len(xs) if xs else None)(
                [p["actual"] for p in flat(ts) if lo <= p["judge"] < hi])
        def corr(ts, key=lambda p: p["judge"]):
            xs = [(key(p), p["actual"]) for p in flat(ts) if key(p) is not None]
            if len(xs) < 3:
                return None
            ma, mb = sum(a for a, _ in xs) / len(xs), sum(b for _, b in xs) / len(xs)
            va, vb = sum((a - ma) ** 2 for a, _ in xs), sum((b - mb) ** 2 for _, b in xs)
            return sum((a - ma) * (b - mb) for a, b in xs) / (va * vb) ** 0.5 if va and vb else None
        app = [p for p in ps if p["judge"] >= 0.8]
        clp = [p for p in ps if p["claims"]]
        allcap = [p for p in clp if p["claims"][0] == 1.0]
        out[doc] = {
            "n": len(ps), "items": len(tasks), "judge_mean": sum(p["judge"] for p in ps) / len(ps),
            "actual_mean": sum(p["actual"] for p in ps) / len(ps), "approved": len(app) / len(ps),
            "approved_n": len(app),
            "approved_wrong": boot(tasks, lambda ts: (lambda a: sum(p["actual"] < 0.5 for p in a) / len(a) if a else None)(
                [p for p in flat(ts) if p["judge"] >= 0.8])),
            "corr": boot(tasks, corr),
            "bands": [(lab, sum(1 for p in ps if lo <= p["judge"] < hi), *boot(tasks, band(lo, hi)))
                      for lo, hi, lab in ((0.0, 0.5, "$<0.5$"), (0.5, 0.8, "$0.5$--$0.8$"), (0.8, 1.01, "$\\geq 0.8$"))],
            "claims_n": len(clp),
            "claims": tuple(sum(p["claims"][i] for p in clp) / len(clp) for i in range(3)) if clp else None,
            "claims_corr": boot(tasks, lambda ts: corr(ts, key=lambda p: p["claims"][0] if p["claims"] else None)) if clp else None,
            "allcap_n": len(allcap),
            "allcap_wrong": (sum(p["actual"] < 0.5 for p in allcap) / len(allcap)) if allcap else None}
    return out


# ------------------------------------------------------------------ representation (A1) and ladder

def representation(recs):
    rep = defaultdict(Counter)
    for r in recs:
        for c in r["candidates"]:
            if (c.get("code") or "").strip():
                f = c.get("flags") or {}
                k = (r["doc"], r["model"])
                rep[k]["n"] += 1
                for fl in ("string_encoding", "imports_cslib", "imports_logikey", "deep_embedding", "deontic_operators"):
                    rep[k][fl] += bool(f.get(fl))
    return {k: {fl: v[fl] / v["n"] for fl in v if fl != "n"} | {"n": v["n"]} for k, v in rep.items()}


def ladder(refs, recs, lad):
    cold = {r["uid"]: r for r in recs}
    out = defaultdict(list)
    for r in lad:
        ref = refs.get(r["task"]) or {}
        mr = cold.get(r["uid"])
        for arm, c in [("library", pick(r, "library")), ("schema", pick(r, "schema"))] + \
                      ([("cold refine", pick(mr, "refine"))] if mr else []):
            o = outcomes(c, ref)
            if o:
                out[(r["doc"], r["model"], r["target"], arm)].append(
                    {"task": r["task"], "compiled": int(bool(c and c.get("accepted"))), "picks": 1,
                     "proves_all": sum(p for _, _, p in o), "sit": len(o)})
    return {k: {"n": len(v), "C": boot(v, ratio("compiled", "picks")), "P": boot(v, ratio("proves_all", "sit"))}
            for k, v in out.items()}


# ------------------------------------------------------------------ TeX output helpers

def f2(x):
    return "--" if x is None else f"{x:.2f}"


def pc(x):
    return "--" if x is None else f"{100 * x:.0f}\\%"


def ci(t, fmt=f2):
    pt, lo, hi = t
    if pt is None:
        return "--"
    return fmt(pt) + (f"\\,{{\\scriptsize[{fmt(lo)}, {fmt(hi)}]}}" if lo is not None else "")


def macro(name, val):
    return f"\\newcommand{{\\{name}}}{{{val}}}\n"


def num_macros(res):
    s = "% generated by make_numbers.py -- do not edit\n"
    s += "\\providecommand{\\pending}{\\textcolor{gray}{\\textit{[pending]}}}\n"
    cal, t3r = res["results"].get("calibration", {}), res["results"].get("t3_reference", {})
    s += macro("CalExactCov", pc(cal.get("majority_coverage"))) + macro("CalExactAcc", pc(cal.get("majority_accuracy_where_majority")))
    tw = cal.get("three_way", {})
    s += macro("CalThreeCov", pc(tw.get("majority_coverage"))) + macro("CalThreeAcc", pc(tw.get("majority_accuracy_where_majority")))
    s += macro("CalThreeAccNum", f2(tw.get("majority_accuracy_where_majority")))
    s += macro("CalSit", str(cal.get("situations", "--")))
    s += macro("TthreeUnits", str(t3r.get("units", "--"))) + macro("TthreeSit", str(t3r.get("situations", "--")))
    s += macro("TthreeMaj", pc(t3r.get("situation_majority_rate")))
    s += macro("SpendTotal", f"\\${res['results'].get('spend', {}).get('total', 0):.2f}")
    s += macro("NTone", str(res["n_t1"])) + macro("NToneSit", str(res["n_t1_sit"]))
    tri = res["triples"]
    def put(prefix, doc, m, tg):
        k = (doc, m, tg)
        fn = {"Inex": "inexpressible", "NoComp": "nocompile", "Unf": "unfaithful", "Wrong": "wrong", "Unpr": "unproved"}
        if k not in tri:
            return "".join(macro(f"{prefix}{x}", "\\pending") for x in ("C", "K", "P", "Pall", *fn))
        return "".join(macro(f"{prefix}{x}", f2(tri[k][x][0])) for x in ("C", "K", "P", "Pall")) + \
            "".join(macro(f"{prefix}{x}", pc(tri[k]["funnel"][c])) for x, c in fn.items())
    for doc, _ in DOCS:
        for m in MORDER:
            for tg in PNAME:
                s += put(re.sub(r"[^A-Za-z]", "", f"X{doc}{m}{tg}").replace("T1", "Tone"), doc, m, tg)
    j = res["judge"]
    s += macro("JudgeSource", "every formalization that type-checks" if j["source"] == "stage" else
               "the formalization stages' own judgments (T1 pool samples only)")
    for doc, _ in DOCS:
        tag = {"T1": "Tone", "cc": "Cc", "ms": "Ms"}[doc]
        if doc in j:
            d = j[doc]
            s += macro(f"J{tag}N", str(d["n"])) + macro(f"J{tag}Mean", f2(d["judge_mean"]))
            s += macro(f"J{tag}Actual", f2(d["actual_mean"])) + macro(f"J{tag}Approved", pc(d["approved"]))
            s += macro(f"J{tag}AppWrong", pc(d["approved_wrong"][0])) + macro(f"J{tag}Corr", f2(d["corr"][0]))
            s += macro(f"J{tag}CorrCI", ci(d["corr"]))
            for i, (lab, n, pt, lo, hi) in enumerate(d["bands"]):
                s += macro(f"J{tag}Band{'abc'[i]}", f2(pt)) + macro(f"J{tag}Band{'abc'[i]}N", str(n))
            if d["claims"]:
                s += macro(f"J{tag}Claims", " / ".join(pc(x) for x in d["claims"]))
                s += macro(f"J{tag}AllCapWrong", pc(d["allcap_wrong"])) + macro(f"J{tag}AllCapN", str(d["allcap_n"]))
            else:
                s += "".join(macro(f"J{tag}{x}", "\\pending") for x in ("Claims", "AllCapWrong", "AllCapN"))
        else:
            s += "".join(macro(f"J{tag}{x}", "\\pending") for x in
                         ("N", "Mean", "Actual", "Approved", "AppWrong", "Corr", "CorrCI", "Banda", "Bandb", "Bandc",
                          "BandaN", "BandbN", "BandcN", "Claims", "AllCapWrong", "AllCapN"))
    for m, g in res["phen"].items():
        s += macro(f"Gap{m.capitalize()}", ci(g["gap"])) + macro(f"Ref{m.capitalize()}", f2(g["ref"][0]))
        s += macro(f"Norm{m.capitalize()}", f2(g["norm"][0]))
    for m in MORDER:
        if m not in res["phen"]:
            s += "".join(macro(f"{x}{m.capitalize()}", "\\pending") for x in ("Gap", "Ref", "Norm"))
    for doc, _ in DOCS:
        for t in TECHS[1:]:
            nm = f"Tech{ {'T1': 'Tone', 'cc': 'Cc', 'ms': 'Ms'}[doc] }{t.replace('_', '').capitalize()}".replace(" ", "")
            k = (doc, t)
            s += macro(nm, ci(res["tech"][k][:3]) if k in res["tech"] else "\\pending")
    rep = res["rep"]
    se = [v["string_encoding"] for (doc, m), v in rep.items() if m == "qwen" and doc != "T1"]
    so = [v["string_encoding"] for (doc, m), v in rep.items() if m in ("sol", "luna") and doc != "T1"]
    s += macro("StrQwenDocsLo", pc(min(se)) if se else "--") + macro("StrQwenDocsHi", pc(max(se)) if se else "--")
    s += macro("StrGptDocsHi", pc(max(so)) if so else "--")
    lib = max([v.get("imports_cslib", 0) + v.get("imports_logikey", 0) for v in rep.values()] or [0])
    s += macro("LibMax", pc(lib))
    mult = [x for x in res["results"].get("multiplicity", []) if x.get("tier") == "T1"]
    if mult:
        s += macro("MultLo", pc(min(x["share_with_more_than_one"] for x in mult)))
        s += macro("MultHi", pc(max(x["share_with_more_than_one"] for x in mult)))
    prox = [x for x in res["results"].get("proxies", []) if x.get("sc_centrality") is not None]
    if prox:
        s += macro("ScLo", f2(min(x["sc_centrality"] for x in prox))) + macro("ScHi", f2(max(x["sc_centrality"] for x in prox)))
        s += macro("ProxPosMax", str(max(x["positives"] for x in prox)))
    L = res["ladder"]
    for m in ("qwen", "claude"):
        for tg in PNAME:
            for arm, an in (("library", "Lib"), ("schema", "Sch"), ("cold refine", "Ref")):
                k = ("T1", m, tg, arm)
                nm = f"Lad{m.capitalize()}{PNAME[tg]}{an}"
                s += macro(nm + "C", pc(L[k]["C"][0]) if k in L else "\\pending")
                s += macro(nm + "P", f2(L[k]["P"][0]) if k in L else "\\pending")
    return s


# ------------------------------------------------------------------ tables

def tab_triples(res):
    tri = res["triples"]
    lines = ["\\begin{tabular}{llr ccc c}", "\\toprule",
             "Corpus & Formalizer & items & Compiles & Knows & Proves & Proves, all \\\\",
             " & (prover) & & (share) & (given compiles) & (given compiles) & (= funnel top) \\\\", "\\midrule"]
    for doc, dname in DOCS:
        first = True
        for m in MORDER:
            for tg in PNAME:
                k = (doc, m, tg)
                if k not in tri:
                    continue
                t = tri[k]
                lines.append(f"{dname if first else ''} & {MNAME[m]} ({PNAME[tg]}) & {t['n']} & {ci(t['C'])} & "
                             f"{ci(t['K'])} & {ci(t['P'])} & {ci(t['Pall'])} \\\\")
                first = False
        if not first:
            lines.append("\\addlinespace")
    lines[-1] = "\\bottomrule"
    lines.append("\\end{tabular}")
    return "\n".join(lines) + "\n"


def tab_ladder(res):
    L = res["ladder"]
    lines = ["\\begin{tabular}{lll ccc}", "\\toprule",
             "Corpus & Formalizer & Prover & Cold refinement & Library named & Schema first \\\\", "\\midrule"]
    for doc, dname in DOCS:
        for m in ("qwen", "claude"):
            for tg in PNAME:
                cellv = []
                for arm in ("cold refine", "library", "schema"):
                    k = (doc, m, tg, arm)
                    cellv.append(f"{pc(L[k]['C'][0])} / {f2(L[k]['P'][0])}" if k in L else "--")
                if any(k for k in L if k[:3] == (doc, m, tg) and k[3] != "cold refine"):
                    lines.append(f"{dname} & {MNAME[m]} & {PNAME[tg]} & " + " & ".join(cellv) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines) + "\n"


def tab_gap(res):
    """A6: proved-and-right share, reference vs normative phenomena, synthetic texts and documents."""
    lines = ["\\begin{tabular}{ll ccc}", "\\toprule",
             "Corpus & Formalizer & Reference phenomena & Normative phenomena & Difference \\\\", "\\midrule"]
    for m, g in res["phen"].items():
        lines.append(f"T1 (synthetic) & {MNAME[m]} & {f2(g['ref'][0])} & {f2(g['norm'][0])} & {ci(g['gap'])} \\\\")
    pd = res.get("phen_docs") or {}
    for doc, dname in DOCS[1:]:
        for m in MORDER:
            g = pd.get((doc, m))
            if g:
                lines.append(f"{dname} & {MNAME[m]} & {f2(g['ref'][0])} & {f2(g['norm'][0])} & {ci(g['gap'])} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines) + "\n"


def tab_judge(res):
    j = res["judge"]
    lines = ["\\begin{tabular}{l r c c c c c}", "\\toprule",
             "Corpus & $n$ & Judge mean & Approved ($\\geq 0.8$) & Approved but $<0.5$ right & $r$(judge, proves) & "
             "Rules captured / distorted / missing \\\\", "\\midrule"]
    for doc, dname in DOCS:
        if doc not in j:
            lines.append(f"{dname} & \\multicolumn{{6}}{{c}}{{\\pending}} \\\\")
            continue
        d = j[doc]
        cl = " / ".join(pc(x) for x in d["claims"]) if d["claims"] else "\\pending"
        lines.append(f"{dname} & {d['n']} & {f2(d['judge_mean'])} & {pc(d['approved'])} & {ci(d['approved_wrong'], pc)} & "
                     f"{ci(d['corr'])} & {cl} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ figures (plain TikZ; coordinates computed here)

def fig_funnel(res):
    """Horizontal 100% bars, one per (corpus, formalizer, prover), segments in pipeline order."""
    tri = res["triples"]
    rows = [(dname, k) for doc, dname in DOCS for m in MORDER for tg in PNAME for k in [(doc, m, tg)] if k in tri]
    W_, h, gap = 9.0, 0.36, 0.14
    s = ["\\begin{tikzpicture}[x=1cm,y=1cm,font=\\scriptsize]"]
    for c, col in RAMP.items():
        s.append(f"\\definecolor{{f{c}}}{{HTML}}{{{col}}}")
    s.append(f"\\definecolor{{ink}}{{HTML}}{{{INK}}}\\definecolor{{ink2}}{{HTML}}{{{INK2}}}\\definecolor{{grid}}{{HTML}}{{{GRID}}}")
    y, last_doc = 0.0, None
    for dname, k in rows:
        if dname != last_doc:
            y -= 0.18 if last_doc else 0
            s.append(f"\\node[anchor=west,font=\\scriptsize\\bfseries,text=ink] at (-4.1,{y + 0.05:.2f}) {{{dname}}};")
            y -= 0.42
            last_doc = dname
        fn, x = tri[k]["funnel"], 0.0
        s.append(f"\\node[anchor=east,text=ink] at (-0.1,{y + h / 2:.2f}) {{{MNAME[k[1]]}, {PNAME[k[2]]}}};")
        for c in CATS:
            w = fn[c] * W_
            if w > 0:
                s.append(f"\\fill[f{c}] ({x:.3f},{y:.3f}) rectangle ({x + w:.3f},{y + h:.3f});")
                if x > 0:
                    s.append(f"\\draw[white,line width=0.6pt] ({x:.3f},{y:.3f}) -- ({x:.3f},{y + h:.3f});")
                if w > 0.55:
                    txt = "white" if c not in ("nocompile", "inexpressible") else "ink"
                    s.append(f"\\node[text={txt},font=\\tiny] at ({x + w / 2:.3f},{y + h / 2:.3f}) {{{100 * fn[c]:.0f}}};")
            x += w
        y -= h + gap
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        s.append(f"\\draw[ink2] ({t * W_:.2f},{y + h + gap - 0.02:.2f}) -- ({t * W_:.2f},{y + h + gap - 0.1:.2f});")
        s.append(f"\\node[below,text=ink2] at ({t * W_:.2f},{y + h + gap - 0.08:.2f}) {{{int(t * 100)}\\%}};")
    for i, c in enumerate(CATS):          # legend: fixed 3-column grid, in pipeline order
        lx, ly = -4.0 + (i % 3) * 4.3, y - 0.5 - (i // 3) * 0.32
        s.append(f"\\fill[f{c}] ({lx:.2f},{ly:.2f}) rectangle ({lx + 0.28:.2f},{ly + 0.2:.2f});")
        s.append(f"\\node[anchor=west,text=ink] at ({lx + 0.32:.2f},{ly + 0.1:.2f}) {{{CATNAME[c]}}};")
    s.append("\\end{tikzpicture}")
    return "\n".join(s) + "\n"


def fig_knows_proves(res):
    """Dumbbell: knows (open) and proves (filled), both given compiles, with 95% intervals; answer-key ceiling line
    on the document rows."""
    tri = res["triples"]
    rows = [(doc, dname, k) for doc, dname in DOCS for m in MORDER for tg in PNAME for k in [(doc, m, tg)] if k in tri]
    W_, step = 8.0, 0.34
    ceil = res["ceiling"]
    s = ["\\begin{tikzpicture}[x=1cm,y=1cm,font=\\scriptsize]",
         f"\\definecolor{{ink}}{{HTML}}{{{INK}}}\\definecolor{{ink2}}{{HTML}}{{{INK2}}}\\definecolor{{grid}}{{HTML}}{{{GRID}}}"
         f"\\definecolor{{acc}}{{HTML}}{{{ACC}}}"]
    y, last, spans = 0.0, None, []
    for doc, dname, k in rows:
        if doc != last:
            if last is not None:
                y -= 0.15
            s.append(f"\\node[anchor=west,font=\\scriptsize\\bfseries,text=ink] at (-4.1,{y:.2f}) {{{dname}}};")
            y -= 0.36
            spans.append([doc, y + 0.2, None])
            last = doc
        t = tri[k]
        K, P = t["K"], t["P"]
        s.append(f"\\node[anchor=east,text=ink] at (-0.1,{y:.2f}) {{{MNAME[k[1]]}, {PNAME[k[2]]}}};")
        s.append(f"\\draw[grid] (0,{y:.2f}) -- ({W_},{y:.2f});")
        if K[0] is not None and P[0] is not None:
            s.append(f"\\draw[ink2,line width=1.2pt] ({P[0] * W_:.3f},{y:.2f}) -- ({K[0] * W_:.3f},{y:.2f});")
            for v, sty in ((K, "draw=acc,fill=white"), (P, "draw=white,fill=acc")):
                if v[1] is not None:
                    s.append(f"\\draw[acc,line width=0.5pt] ({v[1] * W_:.3f},{y:.2f}) ++(0,-0.06) -- ++(0,0.12) "
                             f"({v[1] * W_:.3f},{y:.2f}) -- ({v[2] * W_:.3f},{y:.2f}) ++(0,-0.06) -- ++(0,0.12);")
            s.append(f"\\fill[draw=acc,fill=white,line width=1pt] ({K[0] * W_:.3f},{y:.2f}) circle (0.075);")
            s.append(f"\\fill[draw=white,fill=acc,line width=0.6pt] ({P[0] * W_:.3f},{y:.2f}) circle (0.085);")
        spans[-1][2] = y - 0.17
        y -= step
    for doc, top, bot in spans:
        if doc != "T1" and ceil is not None:
            s.append(f"\\draw[ink,dashed,line width=0.6pt] ({ceil * W_:.3f},{top:.2f}) -- ({ceil * W_:.3f},{bot:.2f});")
    if ceil is not None and any(d != "T1" for d, _, _ in spans):
        top = next(t for d, t, _ in spans if d != "T1")
        s.append(f"\\node[anchor=south,text=ink,font=\\tiny,align=center] at ({ceil * W_:.3f},{top:.2f}) "
                 f"{{answer-key ceiling {ceil:.2f}}};")
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        s.append(f"\\node[below,text=ink2] at ({t * W_:.2f},{y + step - 0.15:.2f}) {{{t:.2f}}};")
    ly = y + step - 0.65
    s.append(f"\\fill[draw=acc,fill=white,line width=1pt] (0.1,{ly:.2f}) circle (0.075);"
             f"\\node[anchor=west,text=ink] at (0.22,{ly:.2f}) {{knows: verdict right (proved or not)}};")
    s.append(f"\\fill[draw=white,fill=acc] (0.1,{ly - 0.3:.2f}) circle (0.085);"
             f"\\node[anchor=west,text=ink] at (0.22,{ly - 0.3:.2f}) {{proves: verdict proved, faithful, right}};")
    s.append("\\end{tikzpicture}")
    return "\n".join(s) + "\n"


def fig_techniques(res):
    """Paired effect of each technique vs zero-shot (difference in pooled proves-all), 95% cluster-bootstrap CI;
    one panel per corpus."""
    te = res["tech"]
    docs = [(d, n) for d, n in DOCS if any(k[0] == d for k in te)]
    pw, step, rng_ = 3.3, 0.36, 0.5
    s = ["\\begin{tikzpicture}[x=1cm,y=1cm,font=\\scriptsize]",
         f"\\definecolor{{ink}}{{HTML}}{{{INK}}}\\definecolor{{ink2}}{{HTML}}{{{INK2}}}\\definecolor{{grid}}{{HTML}}{{{GRID}}}"
         f"\\definecolor{{acc}}{{HTML}}{{{ACC}}}"]
    X = lambda v, ox: ox + (v + rng_) / (2 * rng_) * pw
    for i, t in enumerate(TECHS[1:]):
        s.append(f"\\node[anchor=east,text=ink] at (-0.1,{-i * step:.2f}) {{{TNAME[t]}}};")
    for j, (doc, dname) in enumerate(docs):
        ox = j * (pw + 0.9)
        yb = -(len(TECHS) - 2) * step - 0.25
        s.append(f"\\node[anchor=south,text=ink,font=\\scriptsize\\bfseries] at ({ox + pw / 2:.2f},0.22) {{{dname}}};")
        for v in (-0.5, -0.25, 0.25, 0.5):
            s.append(f"\\draw[grid] ({X(v, ox):.2f},0.2) -- ({X(v, ox):.2f},{yb:.2f});")
        s.append(f"\\draw[ink2] ({X(0, ox):.2f},0.2) -- ({X(0, ox):.2f},{yb:.2f});")
        for v in (-0.5, 0, 0.5):
            s.append(f"\\node[below,text=ink2] at ({X(v, ox):.2f},{yb:.2f}) {{{v:+.1f}}};".replace("+0.0", "0"))
        for i, t in enumerate(TECHS[1:]):
            k = (doc, t)
            if k not in te or te[k][0] is None:
                continue
            pt, lo, hi = te[k][:3]
            y = -i * step
            if lo is not None:
                s.append(f"\\draw[acc,line width=0.8pt] ({X(max(lo, -rng_), ox):.3f},{y:.2f}) -- ({X(min(hi, rng_), ox):.3f},{y:.2f});")
            s.append(f"\\fill[acc,draw=white,line width=0.6pt] ({X(max(min(pt, rng_), -rng_), ox):.3f},{y:.2f}) circle (0.08);")
    s.append("\\end{tikzpicture}")
    return "\n".join(s) + "\n"


def fig_judge(res):
    """Actual proves-score by judge band (95% CI), one group per corpus; n under each bar."""
    j = res["judge"]
    docs = [(d, n) for d, n in DOCS if d in j]
    bw, gapb, gapg, H = 0.55, 0.12, 0.6, 3.2
    s = ["\\begin{tikzpicture}[x=1cm,y=1cm,font=\\scriptsize]",
         f"\\definecolor{{ink}}{{HTML}}{{{INK}}}\\definecolor{{ink2}}{{HTML}}{{{INK2}}}\\definecolor{{grid}}{{HTML}}{{{GRID}}}"
         f"\\definecolor{{b1}}{{HTML}}{{{RAMP['nocompile']}}}\\definecolor{{b2}}{{HTML}}{{{RAMP['unproved']}}}"
         f"\\definecolor{{b3}}{{HTML}}{{{RAMP['correct']}}}"]
    total = len(docs) * (3 * bw + 2 * gapb) + (len(docs) - 1) * gapg
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        s.append(f"\\draw[{'ink2' if v == 0 else 'grid'}] (0,{v * H:.2f}) -- ({total:.2f},{v * H:.2f});")
        s.append(f"\\node[anchor=east,text=ink2] at (-0.05,{v * H:.2f}) {{{v:.2f}}};")
    x = 0.0
    for doc, dname in docs:
        x0 = x
        for i, (lab, n, pt, lo, hi) in enumerate(j[doc]["bands"]):
            if pt is not None:
                s.append(f"\\fill[b{i + 1}] ({x:.2f},0) rectangle ({x + bw:.2f},{max(pt * H, 0.02):.3f});")
                if lo is not None:
                    s.append(f"\\draw[ink,line width=0.6pt] ({x + bw / 2:.3f},{lo * H:.3f}) -- ({x + bw / 2:.3f},{hi * H:.3f});")
                s.append(f"\\node[anchor=south,text=ink,font=\\tiny] at ({x + bw / 2:.3f},{(hi if hi is not None else pt) * H:.3f}) {{{pt:.2f}}};")
            s.append(f"\\node[below,text=ink2,font=\\tiny,align=center] at ({x + bw / 2:.3f},-0.02) {{{lab}\\\\$n{{=}}{n}$}};")
            x += bw + gapb
        s.append(f"\\node[below,text=ink,font=\\scriptsize\\bfseries] at ({(x0 + x - gapb) / 2:.2f},-0.62) {{{dname}}};")
        x += gapg - gapb
    s.append(f"\\node[rotate=90,text=ink2,anchor=south] at (-0.6,{H / 2:.2f}) {{actual proves-score}};")
    s.append("\\end{tikzpicture}")
    return "\n".join(s) + "\n"


# ------------------------------------------------------------------ main

def main():
    refs, recs, lad = load()
    res = {"results": json.loads((W / "results.json").read_text()) if (W / "results.json").exists() else {}}
    cs = cells(refs, recs)
    res["triples"] = {k: triple(v) for k, v in cs.items()}
    res["tech"] = tech_effects(refs, recs)
    res["phen"] = phen_gap(refs, recs)
    res["judge"] = judge(refs, recs)
    res["rep"] = representation(recs)
    res["ladder"] = ladder(refs, recs, lad)
    res["phen_docs"] = phen_gap_docs(refs, recs)
    res["mult_docs"] = doc_multiplicity(recs)
    (G / "tab_gap.tex").write_text(tab_gap(res))
    res["ceiling"] = (res["results"].get("calibration", {}).get("three_way", {}) or {}).get("majority_accuracy_where_majority")
    t1 = jl(D / "t1_tasks.jsonl")
    res["n_t1"], res["n_t1_sit"] = len(t1), sum(len(t["situations"]) for t in t1)
    (G / "numbers.tex").write_text(num_macros(res))
    (G / "tab_triples.tex").write_text(tab_triples(res))
    (G / "tab_ladder.tex").write_text(tab_ladder(res))
    (G / "tab_judge.tex").write_text(tab_judge(res))
    (G / "fig_funnel.tex").write_text(fig_funnel(res))
    (G / "fig_knows_proves.tex").write_text(fig_knows_proves(res))
    (G / "fig_techniques.tex").write_text(fig_techniques(res))
    (G / "fig_judge.tex").write_text(fig_judge(res))
    # a plain-text dump for checking numbers by eye
    dump = {"triples": {"|".join(k): {x: v[x] for x in ("n", "C", "K", "P", "Pall", "funnel")} for k, v in res["triples"].items()},
            "tech": {"|".join(k): v for k, v in res["tech"].items()}, "phen": res["phen"], "judge": res["judge"],
            "ladder": {"|".join(k): v for k, v in res["ladder"].items()}, "ceiling": res["ceiling"],
            "phen_docs": {("|".join(k) if isinstance(k, tuple) else k): v for k, v in res["phen_docs"].items()},
            "mult_docs": {"|".join(k): v for k, v in res["mult_docs"].items()}}
    (G / "numbers_dump.json").write_text(json.dumps(dump, indent=1, default=str))
    print(f"wrote {G} from {ROOT}")


if __name__ == "__main__":
    main()
