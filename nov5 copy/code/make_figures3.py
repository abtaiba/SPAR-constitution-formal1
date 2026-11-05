"""Figures for nov1results/result3.tex (pilot 3, read -> encode), read from harness/runs/small_or_v3
(and small_or_v2 / small_or for pilots 2 and 1).

    python3 nov1results/make_figures3.py [--proofswap PATH]   # writes nov1results/fig3_*.pdf and numbers3.json

--proofswap points to the JSON written by the post-hoc Lean diagnostic (candidate id -> status after replacing only
the closing proof tactic); without it the 'proof step replaced' bars are omitted.
"""
import argparse
import collections
import csv
import json

import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent / "harness" / "runs"
P3, P2, P1 = RUNS / "small_or_v3", RUNS / "small_or_v2", RUNS / "small_or"
DOCS = {"cc": ("claude", "Claude's Constitution"), "ms": ("model_spec", "OpenAI Model Spec")}
CONDS = ["direct", "direct_fewshot", "direct_refine", "schema", "schema_refine"]

# reference palette (light mode), categorical slots in fixed order; text and surface tokens
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
NEUTRAL = "#b9b7b0"
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e2dc"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
                     "savefig.facecolor": SURFACE})


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def clean(ax, grid="x"):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    getattr(ax, f"{grid}axis").grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(HERE / name, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- figure 1: the pipeline

def fig_pipeline():
    fig, ax = plt.subplots(figsize=(7.8, 5.0))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 72)
    ax.axis("off")

    def box(x, y, w, h, title, body, fill, lw=0.8):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", linewidth=lw,
                                    edgecolor=INK2, facecolor=fill))
        ax.text(x + w / 2, y + h - 2.0, title, ha="center", va="top", fontsize=7.6, color=INK, weight="bold")
        ax.text(x + w / 2, y + h - 5.6, body, ha="center", va="top", fontsize=6.2, color=INK2, linespacing=1.25)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=9, color=INK2, linewidth=0.9))

    data, model, check = "#eaf2fb", "#fdeee6", "#e7f6ef"
    # row 1: building the dataset (five steps; read and encode are new in pilot 3)
    y1, h1 = 42, 20
    box(0.5, y1, 17, h1, "1  Clean & split", "front matter removed\nsentence ids,\npages / lines\nno model", data)
    box(20.5, y1, 17, h1, "2  Triage", "label sentences\nN C V U X\nflash-lite", model)
    box(40.5, y1, 18, h1, "3a  Read (new)", "plain-language reading\nof each rule: bearer,\nforce, action, conditions\n(stated / implied),\nexceptions, standalone", model, lw=1.6)
    box(61.5, y1, 18, h1, "3b  Encode (new)", "map reading to the\ndocument's vocabulary;\nflip force if only the\nopposite symbol exists;\nlist what is unmapped", model, lw=1.6)
    box(82.5, y1, 17, h1, "4  Build, validate", "our code parses JSON,\nnormalises notation,\nbuilds v0.6, checks\nschema + arity", check)
    for a, b in ((18.3, 20.5), (38.3, 40.5), (59.3, 61.5), (80.3, 82.5)):
        arrow(a, y1 + h1 / 2, b, y1 + h1 / 2)
    # row 2: the round trip
    y2, h2 = 12, 19
    box(82.5, y2, 17, h2, "5  Oracle", "compile each\nannotation in Lean 4\nand Isabelle\nz3 witness theorem\nup to 20 items", check)
    box(59.5, y2, 20, h2, "6  Formalize", "Qwen3-Coder\ndirect, few-shot, schema\n(+ refine), syntax\ntemplate in all", model)
    box(38.5, y2, 18, h2, "7  Check", "prover = hard critic\nmust compile and\ncontain the witness\ntheorem", check)
    box(19.5, y2, 16, h2, "8  Translate", "Phi-4: theory ->\none English\nsentence", model)
    box(0.5, y2, 16, h2, "9  Compare", "Gemini judge vs.\nthe reading's\nstandalone sentence:\nslots, critical", check)
    arrow(91, y1 - 0.6, 91, y2 + h2 + 0.6)
    for a, b in ((82.1, 79.9), (59.1, 56.9), (38.1, 35.9), (19.1, 16.9)):
        arrow(a, y2 + h2 / 2, b, y2 + h2 / 2)
    ax.text(50, 6.0, "Controls: the oracle compiles the extracted annotation itself; mutants flip the force or drop a "
                     "condition or exception.", ha="center", fontsize=6.8, color=INK2)
    ax.text(50, 2.2, "Each document runs separately: its own vocabulary, workspace, caches and results. "
                     "Models answer in plain JSON; no provider-enforced schema.", ha="center", fontsize=6.8, color=INK2)
    for (lab, c), x in zip((("data preparation (no model)", data), ("language model", model),
                            ("deterministic code / prover", check)), (10, 42, 68)):
        ax.add_patch(FancyBboxPatch((x - 3.2, 67.4), 2.2, 2.2, boxstyle="round,pad=0.1", facecolor=c, edgecolor=INK2,
                                    linewidth=0.6))
        ax.text(x - 0.4, 68.5, lab, va="center", fontsize=7, color=INK2)
    save(fig, "fig3_pipeline.pdf")


# ---------------------------------------------------------------- figure 2: what happened to each reading

FATES = ["encoded as a rule", "encoded as a definition", "outside the vocabulary", "not a rule / not action-guiding",
         "other unsupported"]


def reading_fates(t):
    log = jl(P3 / t / "dataset" / "out" / "extraction_log.jsonl")
    c = collections.Counter()
    for e in log:
        if "dropped" in e or e["kind"] in ("bad", "unencoded"):
            continue
        if e["kind"] == "norm":
            c[FATES[0]] += 1
        elif e["kind"] in ("constitutive", "counts_as"):
            c[FATES[1]] += 1
        elif e.get("reason") == "outside_vocabulary":
            c[FATES[2]] += 1
        elif e.get("reason") == "not_action_guiding":
            c[FATES[3]] += 1
        else:
            c[FATES[4]] += 1
    return c


def fig_readings(D):
    fig, ax = plt.subplots(figsize=(6.8, 1.95))
    for row, t in enumerate(["ms", "cc"]):
        c, left = D[t]["fates"], 0
        for name, col in zip(FATES, SERIES):
            w = c.get(name, 0)
            ax.barh(row, w, left=left, color=col, edgecolor=SURFACE, linewidth=2, height=0.62,
                    label=name if row == 1 else None)
            if w >= 8:
                ax.text(left + w / 2, row, str(w), ha="center", va="center", color=INK, fontsize=8)
            left += w
    ax.set_yticks([0, 1], [f"{DOCS['ms'][1]}\n({sum(D['ms']['fates'].values())} units)",
                           f"{DOCS['cc'][1]}\n({sum(D['cc']['fates'].values())} units)"])
    ax.set_xlabel("annotation units after read -> encode (one sentence can yield several readings)")
    clean(ax)
    ax.legend(ncol=3, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.02), fontsize=7.5, labelcolor=INK2)
    save(fig, "fig3_readings.pdf")


# ---------------------------------------------------------------- figure 3: coverage across pilots

def dataset_size(root, t, name):
    data = json.loads((root / t / "dataset" / "out" / name).read_text())
    return len(data["norms"])


def n_coverage(root, t):
    """Share of sentences triaged N that are cited by at least one rule or definition."""
    out = root / t / "dataset" / "out"
    tri = {x["sid"]: x["label"] for x in jl(out / "triage.jsonl")}
    cited = set()
    for e in jl(out / "extraction_log.jsonl"):
        if e["kind"] in ("norm", "constitutive", "counts_as") and "dropped" not in e:
            cited |= set(e["sentences"])
    n = {s for s, l in tri.items() if l == "N"}
    return len(n & cited), len(n)


def fig_coverage(D):
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.3))
    pilots = [("pilot 1", NEUTRAL), ("pilot 2", SERIES[0]), ("pilot 3", SERIES[1])]
    ax = axes[0]
    for i, t in enumerate(["cc", "ms"]):
        for j, ((lab, col), v) in enumerate(zip(pilots, D[t]["sizes"])):
            x = i + (j - 1) * 0.27
            ax.bar(x, v, width=0.25, color=col, edgecolor=SURFACE, linewidth=2, label=lab if i == 0 else None)
            ax.text(x, v + 2, str(v), ha="center", fontsize=7, color=INK)
    ax.set_xticks([0, 1], ["Constitution", "Model Spec"])
    ax.set_ylabel("rules + definitions in dataset")
    ax.set_ylim(0, 125)
    clean(ax, "y")
    ax = axes[1]
    for i, t in enumerate(["cc", "ms"]):
        for j, ((lab, col), (a, b)) in enumerate(zip(pilots[1:], D[t]["coverage"])):
            x = i + (j - 0.5) * 0.3
            v = a / b * 100
            ax.bar(x, v, width=0.28, color=col, edgecolor=SURFACE, linewidth=2)
            ax.text(x, v + 2, f"{a}/{b}", ha="center", fontsize=7, color=INK)
    ax.set_xticks([0, 1], ["Constitution", "Model Spec"])
    ax.set_ylabel("rule sentences (N) covered (%)")
    ax.set_ylim(0, 85)
    clean(ax, "y")
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=8, labelcolor=INK2, loc="upper center", ncol=3)
    save(fig, "fig3_coverage.pdf")


# ---------------------------------------------------------------- figure 4: compile rates, with the proof-swap check

def fig_compile(D, have_swap):
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.7), sharey=True)
    series = [("lean", "Lean 4 (as run)", SERIES[0]), ("isabelle", "Isabelle/HOL", SERIES[1])]
    if have_swap:
        series.insert(1, ("lean_swap", "Lean 4, closing tactic replaced (post hoc)", SERIES[2]))
    w = 0.8 / len(series)
    for ax, t in zip(axes, ["cc", "ms"]):
        rate = D[t]["compile"]
        xs = range(len(CONDS))
        for k, (key, lab, col) in enumerate(series):
            off = (k - (len(series) - 1) / 2) * w
            vals = [rate[(c, key)] * 100 for c in CONDS]
            ax.bar([x + off for x in xs], vals, width=w * 0.95, color=col, label=lab, edgecolor=SURFACE, linewidth=1.5)
            for x, v in zip(xs, vals):
                ax.text(x + off, v + 2, f"{v:.0f}", ha="center", fontsize=5.8, color=INK)
        ax.set_xticks(list(xs), [c.replace("_", "\n") for c in CONDS], fontsize=7)
        ax.set_ylim(0, 112)
        ax.set_title(DOCS[t][1], fontsize=9, color=INK, loc="left")
        clean(ax, "y")
    axes[0].set_ylabel("compiles with its theorem (%)")
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=7.5, labelcolor=INK2, loc="upper center", ncol=3)
    save(fig, "fig3_compile.pdf")


# ---------------------------------------------------------------- figure 5: why oracle round trips are flagged

# Manual classification of the 22 oracle round trips (Lean) that the judge flagged as critical, from the judge's
# notes, the annotation and the stored reading; see result3.tex, Section 'What the oracle flags reveal'.
ORACLE_CAUSES = {
    "definition (counts-as) not recovered": {"cc": ["CA2", "CA3", "CA4"], "ms": ["CA2", "CA4", "CA7", "CA9"]},
    "action too coarse or wrong": {"cc": ["N2", "N4", "N16"], "ms": ["N7", "N20", "N22", "N27"]},
    "condition dropped or replaced": {"cc": ["N17"], "ms": ["N1", "N25"]},
    "flip described in note, not in annotation": {"cc": ["N3", "N15"], "ms": []},
    "concessive 'even if' read as exception": {"cc": ["N5"], "ms": []},
    "reference holds two rules / judge error": {"cc": [], "ms": ["N39", "N47"]},
}


def fig_oracle_causes():
    names = list(ORACLE_CAUSES)
    fig, ax = plt.subplots(figsize=(6.6, 2.3))
    ys = list(range(len(names)))[::-1]
    left = [0] * len(names)
    for t, c in (("cc", SERIES[0]), ("ms", SERIES[1])):
        vals = [len(ORACLE_CAUSES[n][t]) for n in names]
        ax.barh(ys, vals, left=left, color=c, height=0.6, edgecolor=SURFACE, linewidth=2, label=DOCS[t][1])
        for y, l, v in zip(ys, left, vals):
            if v:
                ax.text(l + v / 2, y, str(v), ha="center", va="center", fontsize=7.5, color=INK)
        left = [a + b for a, b in zip(left, vals)]
    ax.set_yticks(ys, names)
    ax.set_xlabel("oracle round trips flagged as critical (Lean), by cause")
    clean(ax)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK2, loc="lower right")
    save(fig, "fig3_oracle_causes.pdf")


# ---------------------------------------------------------------- data

def load(t, swap):
    out = P3 / t / "dataset" / "out"
    rows = list(csv.DictReader(open(P3 / t / "runs" / "pilot" / "results.csv")))
    comp = {}
    for cond in CONDS:
        for tg in ("lean", "isabelle"):
            rs = [r for r in rows if r["cond"] == cond and r["target"] == tg]
            ok = [r["status"] == "ok" and r["has_witness"].lower() == "true" for r in rs]
            comp[(cond, tg)] = sum(ok) / max(1, len(rs))
            if tg == "lean":
                fixed = [o or swap.get(f"{r['item_id']}__lean__{cond}") == "ok" for r, o in zip(rs, ok)]
                comp[(cond, "lean_swap")] = sum(fixed) / max(1, len(rs))
    faith = {}
    for r in rows:
        try:
            s = float(r["judge_slot_match"])
        except ValueError:
            continue
        kind = "definition" if r["kind"] == "counts_as" else "rule"
        faith.setdefault((r["cond"], kind), []).append((s, r["judge_critical_error"] == "True"))
    stem = DOCS[t][0]
    return {"labels": collections.Counter(x["label"] for x in jl(out / "triage.jsonl")),
            "fates": reading_fates(t),
            "sizes": [dataset_size(P1, t, f"{stem}_v06_silver.json"), dataset_size(P2, t, f"{stem}_v06.json"),
                      dataset_size(P3, t, f"{stem}_v06.json")],
            "coverage": [n_coverage(P2, t), n_coverage(P3, t)],
            "compile": comp,
            "faith": {k: (len(v), statistics.mean(s for s, _ in v), sum(c for _, c in v) / len(v))
                      for k, v in faith.items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proofswap", type=Path)
    a = ap.parse_args()
    swap = json.loads(a.proofswap.read_text()) if a.proofswap else {}
    D = {t: load(t, swap) for t in DOCS}
    fig_pipeline()
    fig_readings(D)
    fig_coverage(D)
    fig_compile(D, bool(swap))
    fig_oracle_causes()
    (HERE / "numbers3.json").write_text(json.dumps(
        {t: {"labels": dict(D[t]["labels"]), "fates": dict(D[t]["fates"]), "sizes_p1_p2_p3": D[t]["sizes"],
             "n_coverage_p2_p3": D[t]["coverage"],
             "compile": {f"{c}/{g}": round(v, 3) for (c, g), v in D[t]["compile"].items()},
             "faith": {f"{c}/{k}": [n, round(m, 3), round(cr, 3)] for (c, k), (n, m, cr) in D[t]["faith"].items()}}
         for t in D} | {"oracle_critical_causes": ORACLE_CAUSES, "proofswap": swap}, indent=1))
    print("wrote fig3_pipeline, fig3_readings, fig3_coverage, fig3_compile, fig3_oracle_causes (.pdf) and numbers3.json")


if __name__ == "__main__":
    main()
