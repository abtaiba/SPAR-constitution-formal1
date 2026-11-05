"""Write the experiment 2 report (LaTeX + figures) from runs/<run>/results.json (contradiction_dataset.py step 8).

    python3 report_experiment2.py --run exp2_test        # needs matplotlib (the system python3 has it)

Writes writingnew/<date>_<time>_experiment2.tex and writingnew/figures/exp2_*.pdf, then builds the PDF with latexmk.
"""
import argparse
import collections
import json
import subprocess
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HARNESS = Path(__file__).resolve().parent
WRITING = HARNESS.parent / "writingnew"
NAMES = {"cc": "Claude's Constitution", "ms": "OpenAI Model Spec"}
COLORS = {"cc": "#2a78d6", "ms": "#eb6834"}  # dataviz reference palette, categorical slots 1 and 2 (light)
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
FLAGS = [("unconditional", "no conditions at all"), ("conditions_dropped", "conditions dropped (no symbol)"),
         ("proxy_mapping", "mapped to a proxy symbol"), ("force_disagrees", "force disagrees with modal words")]


def tex(s):
    s = str(s)
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_"),
                 ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")]:
        s = s.replace(a, b) if a != "\\" else s.replace(a, "\x00")
    return s.replace("\x00", r"\textbackslash{}").replace("’", "'").replace("“", "``").replace("”", "''")


def style(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, length=0, labelsize=9)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def grouped_barh(path, labels, series, xlabel):
    """Horizontal grouped bars: labels top to bottom, one bar per document, value at each bar's end."""
    fig, ax = plt.subplots(figsize=(6.4, 0.5 + 0.62 * len(labels)))
    tags = list(series)
    h = 0.8 / len(tags)
    for i, t in enumerate(tags):
        ys = [len(labels) - 1 - j + (len(tags) / 2 - i - 0.5) * h for j in range(len(labels))]
        bars = ax.barh(ys, series[t], height=h - 0.04, color=COLORS[t], label=NAMES[t], edgecolor="white", linewidth=1)
        for b, v in zip(bars, series[t]):
            ax.text(b.get_width() + 0.3, b.get_y() + b.get_height() / 2, str(v), va="center", fontsize=8, color=INK)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(list(reversed(labels)), color=INK)
    ax.set_xlabel(xlabel, color=MUTED, fontsize=9)
    ax.set_xlim(0, max(max(v) for v in series.values()) * 1.15 + 1)
    style(ax)
    ax.legend(frameon=False, fontsize=8, loc="lower right", labelcolor=INK)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="exp2")
    ap.add_argument("--stamp", default=time.strftime("%Y-%m-%d_%H%M"), help="file name prefix (default: now)")
    a = ap.parse_args()
    res = json.loads((HARNESS / "runs" / a.run / "results.json").read_text())
    docs = res["docs"]
    (WRITING / "figures").mkdir(exist_ok=True)

    # figure 1: from rules to clean contradictions
    stages = ["regulative rules", "same action, opposite force", "jointly satisfiable (Z3)",
              "certified in Isabelle", "no encoding flag"]
    funnel = {}
    for t, d in docs.items():
        rows = d["conflicts"]
        found = [r for r in rows if r["status"] in ("contradiction", "resolved")]
        funnel[t] = [sum(v for k, v in d["norms"].items() if k in ("obligation", "prohibition", "permission")),
                     len(rows), len(found), sum(1 for r in found if r.get("certified")),
                     sum(1 for r in found if r.get("certified") and not r["suspect"])]
    grouped_barh(WRITING / "figures" / "exp2_funnel.pdf", stages, funnel, "count")

    # figure 2: encoding flags of the rules taking part in a contradiction
    flagc = {}
    for t, d in docs.items():
        per_norm = {}
        for r in d["conflicts"]:
            if r["status"] == "contradiction":
                per_norm.update(r["flags"])
        flagc[t] = [sum(1 for fl in per_norm.values() if f in fl) for f, _ in FLAGS]
    grouped_barh(WRITING / "figures" / "exp2_flags.pdf", [lbl for _, lbl in FLAGS], flagc, "rules in a contradiction")

    rows_tex = []
    for t, d in docs.items():
        for r in d["conflicts"]:
            if r["status"] != "contradiction":
                continue
            a_, b_ = r["detail"]
            w = ", ".join(r.get("witness", {}).get("true_facts", [])) or "any state (no fact needed)"
            fl = "; ".join(f"{i}: {', '.join(f.replace('_', ' ') for f in fs)}" for i, fs in r["flags"].items() if fs) or "none"
            rows_tex.append(
                f"\\textbf{{{t.upper()} {a_['id']}/{b_['id']}}} ({r['kind']},\\newline "
                f"\\texttt{{{tex(r['action']).replace(chr(92) + '_', chr(92) + '_' + chr(92) + 'allowbreak{}')}}}) & "
                f"\\textbf{{{a_['id']}}} [{a_['type']}] {tex(a_['standalone'])}\\newline "
                f"\\textbf{{{b_['id']}}} [{b_['type']}] {tex(b_['standalone'])} & "
                f"{tex(w)}\\newline\\emph{{flags:}} {tex(fl)}\\\\\n\\midrule")
    totals = {t: (funnel[t][2], funnel[t][3], funnel[t][4]) for t in docs}
    n_found = sum(v[0] for v in totals.values())
    n_cert = sum(v[1] for v in totals.values())
    n_clean = sum(v[2] for v in totals.values())
    consistent = sum(1 for d in docs.values() for r in d["conflicts"] if r["status"] == "consistent")
    out = WRITING / f"{a.stamp}_experiment2.tex"
    body = rf"""\documentclass[11pt]{{article}}
\usepackage[a4paper,margin=2.2cm]{{geometry}}
\usepackage[T1]{{fontenc}}
\usepackage[utf8]{{inputenc}}
\usepackage{{lmodern}}
\usepackage{{booktabs,array,longtable,graphicx}}
\usepackage{{xcolor}}
\usepackage[colorlinks=true,linkcolor=blue!50!black,urlcolor=blue!50!black]{{hyperref}}
\usepackage{{url}}
\renewcommand{{\UrlBreaks}}{{\do\/\do\-\do\_\do\.}}
\setlength{{\parskip}}{{0.45em}}
\setlength{{\parindent}}{{0pt}}
\setlength{{\emergencystretch}}{{3em}}

\title{{Experiment 2\\[0.3em]\large Contradictions between extracted norms}}
\author{{SPAR Fall 2026}}
\date{{{time.strftime('%-d %B %Y, %H:%M')} (run \texttt{{{tex(a.run)}}})}}

\begin{{document}}
\maketitle

\section{{Question and summary}}
Experiment~1 checked each norm on its own: does its formalization compile, are its own conditions satisfiable, and does its back-translation match the source. It could not find contradictions, because norms were never compared. Experiment~2 asks: \emph{{do the norms extracted from one document contradict each other, and are the contradictions in the document or in the extraction?}}

\textbf{{Result.}} Over the encoded rules of both documents, {sum(len(d['conflicts']) for d in docs.values())} pairs of rules govern the same action with opposite force. In {n_found} of them both rules can apply at once, in a state consistent with the vocabulary; Isabelle certifies {n_cert} of these. Only {consistent} pair is consistent. But \textbf{{{n_found - n_clean} of the {n_found} contradictions involve a rule whose encoding lost information}}: it has no conditions, conditions with no symbol were dropped, it was mapped to a proxy symbol, or its force disagrees with the modal words of the text. {n_clean} contradictions are free of such flags.

So contradiction checking works as intended formally, and on this data it acts mainly as a \emph{{detector of extraction errors}}. Two rules that the document reconciles through a qualifier (``avoid \emph{{unnecessary}} clarifying questions'' vs ``ask clarifying questions when intent is unclear'') contradict once the qualifier has no symbol and is dropped. This gives a concrete, checkable signal for where the vocabulary and the extractor must improve, and a measure of faithfulness that does not depend on an LLM judge.

\section{{Method}}
\begin{{enumerate}}
  \item \textbf{{Data.}} The extracted datasets of experiment~1 (\texttt{{small\_or\_v3}}): Claude's Constitution pages 4--23 and the same amount of Model Spec text, each over its own vocabulary.
  \item \textbf{{Candidate pairs.}} Every pair of regulative rules on the same action with opposite force: obligation vs prohibition is a \emph{{conflict}}, permission vs prohibition a \emph{{tension}}.
  \item \textbf{{Joint satisfiability (Z3).}} For each ground instance of the action, Z3 looks for a state that satisfies the vocabulary's unfoldings and state constraints and both guards. If one exists and no override links the two rules, the pair is a \emph{{contradiction}}. The witness is then made minimal: every fact true in it is needed.
  \item \textbf{{Certification (Isabelle/HOL).}} Each contradiction is compiled into one theory over the shared prelude, where the deontic operators are shallowly embedded (D-26). The theory states that the witness state is coherent, satisfies the constraints, and that \texttt{{conflicting}} (or \texttt{{permitted}} and \texttt{{forbidden}}) holds for the two-rule norm set; Isabelle proves it.
  \item \textbf{{Encoding flags.}} From the extraction log, each rule is flagged if it has no conditions, if conditions in its text had no symbol (\emph{{unmapped}}), if its action or a condition was mapped to a nearby or opposite symbol, or if its force disagrees with the modal words of its sentence. A contradiction with a flagged rule on either side is \emph{{encoding-suspect}}.
\end{{enumerate}}

\section{{Results}}
\begin{{figure}}[h]
\centering
\includegraphics[width=0.9\textwidth]{{figures/exp2_funnel.pdf}}
\caption{{From rules to contradictions, per document. ``No encoding flag'' counts certified contradictions in which neither rule has an encoding flag.}}
\end{{figure}}

\begin{{figure}}[h]
\centering
\includegraphics[width=0.9\textwidth]{{figures/exp2_flags.pdf}}
\caption{{Encoding flags of the rules that take part in a contradiction (a rule can have several flags).}}
\end{{figure}}

\begin{{table}}[h]
\centering\small
\begin{{tabular}}{{@{{}}lrrrrr@{{}}}}
\toprule
document & regulative rules & candidate pairs & contradictions & certified & no flag\\
\midrule
""" + "\n".join(f"{NAMES[t].replace(chr(39), chr(39))} & " + " & ".join(str(x) for x in funnel[t]) + r"\\" for t in docs) + r"""
\bottomrule
\end{tabular}
\caption{Counts behind Figure~1.}
\end{table}

\clearpage
\section{All contradictions}
Witness = the facts true in the minimal state where both rules apply (all others false). Rule text is the extracted one-rule sentence.

{\small
\begin{longtable}{@{}>{\raggedright}p{2.6cm}>{\raggedright}p{8.6cm}>{\raggedright\arraybackslash}p{4.8cm}@{}}
\toprule
\textbf{pair} & \textbf{rules} & \textbf{witness and flags}\\
\midrule
\endhead
""" + "\n".join(rows_tex) + r"""
\end{longtable}
}

\section{What this means for the project}
\begin{itemize}
  \item \textbf{The formal pipeline works end to end.} Rules are compared in one theory, contradictions are found by Z3 and proved in Isabelle with the shallowly embedded operators, with a concrete witness state.
  \item \textbf{Most contradictions are artifacts of a lossy encoding,} mainly qualifiers and conditions the fixed vocabulary cannot express. This supports reporting vocabulary coverage as a result (D-18) and makes the contradiction count a direct measure of extraction faithfulness.
  \item \textbf{Errors become visible.} Some contradictions expose wrong polarity: Constitution N3 (``help humans correct issues'') was encoded as an \emph{obligation} to \texttt{undermine\_oversight}, so it contradicts every rule against undermining oversight. Without the contradiction check this error would pass every per-rule test of experiment~1.
\end{itemize}

\section{Limitations and next steps}
\begin{itemize}
  \item The data are the unreviewed extraction of experiment~1, a 20-page slice; no human has checked the rules or the contradictions.
  \item Values were not extracted for this run, so contradictions are not yet annotated with the values on each side. \path{harness/contradiction_dataset.py} adds a value pass (step 4) for the next run.
  \item Only pairs on the same action are compared. Rules on related actions (e.g.\ \texttt{refuse} and \texttt{follow\_instruction}) can also conflict and are not yet checked.
  \item The flags are heuristic: a flagged contradiction may still be real, and an unflagged one may still come from a wrong mapping.
  \item Next: review the contradictions by hand (real / extraction error), rerun with values and the full documents, and compare the LLM's formalizations against these labels.
\end{itemize}

\section{Files}
\begin{itemize}
  \item Script: \path{harness/contradiction_dataset.py} (steps 5 and 8 for this report); report: \path{harness/report_experiment2.py}
  \item Per document: \path{harness/runs/""" + a.run + r"""/<cc|ms>/conflicts.json}, \path{dataset_with_conflicts.json}, and one Isabelle certificate per contradiction in \path{conflicts/}
  \item Collected results: \path{harness/runs/""" + a.run + r"""/results.json}
\end{itemize}

\end{document}
"""
    out.write_text(body)
    r = subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", out.name], cwd=WRITING,
                       capture_output=True, text=True)
    print(f"wrote {out} (latexmk exit {r.returncode})")


if __name__ == "__main__":
    main()
