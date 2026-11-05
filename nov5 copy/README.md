# nov5: schema, results and sources for the midterm report

A snapshot, made on 2026-11-05, of what stands behind `report/Spar_Midterm_Report_Fall_2026.pdf`. Everything here is a copy. The originals stay in place, and the working versions are the ones at the paths below.

## Contents

| Folder | Contents | Copied from |
|---|---|---|
| `report/` | The midterm report (PDF, 23 pages) | `Spar_Midterm_Report_Fall_2026.pdf` |
| `schema/` | Schema v0.6, its condensed version, example norm annotations, the environment schema and the vocabulary | `v6/`, `schemas/` |
| `results/experiment1_small_or_v3/` | Experiment 1: extraction, oracle and round-trip results, per document (`cc`, `ms`) | `harness/runs/small_or_v3/` |
| `results/experiment2_exp2_test/` | Experiment 2: contradictions, witnesses and Isabelle certificates, per document | `harness/runs/exp2_test/` |
| `results/numbers3.json`, `proofswap3.json` | Numbers behind the figures, including the Lean proof-tactic swap | `nov1results/` |
| `writeups/` | LaTeX source and PDF of the write-ups listed below | `writingnew/`, `nov1results/r4/` |
| `code/` | Scripts that produced the results and figures, the shared prelude and the prompts | `harness/`, `nov1results/`, `writingnew/` |

## Schema files

- `norm_schema_v0.6.json`: the full schema.
- `normwrite.json`: the condensed v0.6 schema written for explanation. All of its field names appear in the report, so it appears to be the source of the excerpts in Appendix 6.5.
- `examples/`: example norm annotations for the Constitution and the Model Spec.
- `environment_schema.json`, `data.json`: the environment schema and the frozen vocabulary that norm annotations refer to.

## Write-ups

Overlap is the share of the report's 8-word phrases that also appear in the document. It is only a rough guide to where the text came from.

| File | What it is | Overlap with report |
|---|---|---|
| `writeups/results4/results4.tex` | Pilot 3 methodology and results, the main source for the appendix | 38% |
| `writeups/shallow.tex` | The prelude's deontic logic and shallow embedding (Appendix 6.6) | 4.6% |
| `writeups/2026-11-02_0948_experiment2.tex` | Experiment 2 report | 2.2% |
| `writeups/2026-11-02_0954_experiments_summary.tex` | Summary of both experiments | 1.5% |
| `writeups/methodology.tex` | Full methodology and related work | 1.0% |
| `writeups/2026-11-02_0939_experiment1.tex` | Experiment 1 report | 0.7% |
| `writeups/schema.tex` | The schema write-up | 0.1% |
| `writeups/decisions.tex` | Decision log, included for context | 0.0% |

## Things to know

- **The report's LaTeX source is not here.** It was not found in `week5/`, so only the PDF is included.
- **Both experiments use the same data.** The extracted datasets in Experiment 2 are byte-identical to those in Experiment 1. That is why `experiment2_exp2_test/summary.md` is headed `small_or_v3`.
- **`results4.pdf` was renamed.** It is a copy of `nov1results/r4/Untitled.pdf`, because `r4/results4.pdf` is corrupted. `Untitled.tex` and `results4.tex` are identical.
- **The Experiment 2 PDF may be out of date.** `2026-11-02_0948_experiment2.tex` was edited at 21:11 on 2 November, after its PDF was built at 09:49. Both are copied as they were.
- **Left out on purpose:**
  - `harness/runs/small_or_v4`, which the write-ups do not use and which has no `report.md` for the Model Spec
  - pilots 1 and 2, and `results3` and `result2`, which `results4` supersedes
  - LaTeX build files
- **The scripts in `code/` will not run from this folder.** They expect the original `week5/` layout and the `rtform` package in `harness/`, so run them from `harness/`. The LaTeX write-ups do build from here.
