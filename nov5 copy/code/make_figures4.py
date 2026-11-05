"""Extra figures for nov1results/results4.tex (pilot 3 on its own, no comparison with earlier pilots).
Reuses the data loading and palette of make_figures3.py; run that first (it writes the fig3_* figures results4 also uses).

    python3 nov1results/make_figures4.py      # writes nov1results/fig4_*.pdf
"""
import json

import matplotlib.pyplot as plt

from make_figures3 import DOCS, GRID, INK, INK2, P3, SERIES, SURFACE, clean, jl, load, save

STAGES = ["sentences in the slice", "sentences triaged N or C", "readings (rule or definition)",
          "valid rules + definitions", "compile in Lean and Isabelle", "items in the experiment"]


def funnel(t):
    out = P3 / t / "dataset" / "out"
    tri = [x["label"] for x in jl(out / "triage.jsonl")]
    data = json.loads((out / f"{DOCS[t][0]}_v06.json").read_text())
    readings = sum(1 for e in jl(out / "extraction_log.jsonl")
                   if (e.get("reading") or {}).get("kind") in ("rule", "definition"))
    oracle = json.loads((P3 / t / "oracle.json").read_text())
    both = sum(1 for v in oracle.values() if isinstance(v, dict) and all(v.get(k) == "ok" for k in ("lean", "isabelle"))) \
        if isinstance(oracle, dict) else None
    items = sum(1 for x in jl(P3 / t / "items.jsonl") if x["split"] == "dataset")
    return [len(tri), sum(l in ("N", "C") for l in tri), readings, len(data["norms"]), both, items]


def fig_triage(D):
    order = [("N", "rule (N)"), ("C", "definition / status (C)"), ("V", "value (V)"),
             ("U", "normative, not a rule (U)"), ("X", "not normative (X)")]
    fig, ax = plt.subplots(figsize=(6.6, 1.9))
    for row, t in enumerate(["ms", "cc"]):
        lab, total, left = D[t]["labels"], sum(D[t]["labels"].values()), 0
        for (k, name), c in zip(order, SERIES):
            w = lab.get(k, 0) / total * 100
            ax.barh(row, w, left=left, color=c, edgecolor=SURFACE, linewidth=2, height=0.62, label=name if row == 1 else None)
            if w >= 5:
                ax.text(left + w / 2, row, str(lab[k]), ha="center", va="center", color=INK, fontsize=8)
            left += w
    ax.set_yticks([0, 1], [f"{DOCS['ms'][1]}\n({sum(D['ms']['labels'].values())} sentences)",
                           f"{DOCS['cc'][1]}\n({sum(D['cc']['labels'].values())} sentences)"])
    ax.set_xlim(0, 100)
    ax.set_xlabel("share of sentences (%); numbers are sentence counts")
    clean(ax)
    ax.legend(ncol=3, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.02), fontsize=8, labelcolor=INK2)
    save(fig, "fig4_triage.pdf")


def fig_funnel(F):
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.4), sharey=True)
    ys = list(range(len(STAGES)))[::-1]
    for ax, t, c in zip(axes, ["cc", "ms"], SERIES[:2]):
        vals = F[t]
        ax.barh(ys, vals, color=c, height=0.62, edgecolor=SURFACE, linewidth=2)
        for y, v in zip(ys, vals):
            ax.text(v + max(vals) * 0.02, y, str(v), va="center", fontsize=7.5, color=INK)
        ax.set_yticks(ys, STAGES)
        ax.set_xlim(0, max(vals) * 1.15)
        ax.set_title(DOCS[t][1], fontsize=9, color=INK, loc="left")
        clean(ax)
    fig.tight_layout()
    save(fig, "fig4_funnel.pdf")


FAITH_ROWS = [("oracle", "rule", "oracle"), ("direct", "rule", "direct"), ("direct_fewshot", "rule", "direct few-shot"),
              ("direct_refine", "rule", "direct refine"), ("schema", "rule", "schema"),
              ("schema_refine", "rule", "schema refine"), ("mut_drop_condition", "rule", "mutant: condition dropped"),
              ("mut_flip_force", "rule", "mutant: force flipped"), ("oracle", "definition", "oracle, definitions")]


def fig_faith(D):
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.0), sharey=True)
    ys = list(range(len(FAITH_ROWS)))[::-1]
    for ax, idx, title in zip(axes, (1, 2), ("mean slot match (higher is better)", "critical-error rate (lower is better)")):
        for k, (t, col) in enumerate((("cc", SERIES[0]), ("ms", SERIES[1]))):
            vals = [D[t]["faith"][(c, kind)][idx] for c, kind, _ in FAITH_ROWS]
            ax.barh([y + (0.19 if k == 0 else -0.19) for y in ys], vals, height=0.36, color=col,
                    edgecolor=SURFACE, linewidth=1.5, label=DOCS[t][1])
            for y, v in zip(ys, vals):
                ax.text(v + 0.015, y + (0.19 if k == 0 else -0.19), f"{v:.2f}", va="center", fontsize=6, color=INK)
        ax.set_yticks(ys, [lab for *_, lab in FAITH_ROWS])
        ax.set_xlim(0, 1.12)
        ax.set_title(title, fontsize=8.5, color=INK, loc="left")
        ax.axhline(0.5, color=GRID, linewidth=0.8)
        ax.axhline(2.5, color=GRID, linewidth=0.8)
        clean(ax)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=8, labelcolor=INK2, loc="upper center", ncol=2)
    save(fig, "fig4_faith.pdf")


def main():
    D = {t: load(t, {}) for t in DOCS}
    F = {t: funnel(t) for t in DOCS}
    fig_triage(D)
    fig_funnel(F)
    fig_faith(D)
    print("funnel", F)
    print("wrote fig4_triage, fig4_funnel, fig4_faith (.pdf)")


if __name__ == "__main__":
    main()
