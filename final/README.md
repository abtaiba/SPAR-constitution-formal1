# Comparing Autoformalization of Norms and Mathematics: code, data and results

Repository: https://github.com/abtaiba/SPAR-constitution-formal1

This is the reproduction artifact for the SPAR Fall 2026 report *Comparing Autoformalization of Norms and Mathematics* (`finalreportdec14/report.pdf`).

It holds everything needed for three levels of reproduction:

1. **Recompute every number, table and figure in the report** from the stored model outputs and prover verdicts. This is offline, free, and needs only Python 3 and LaTeX.
2. **Re-check any stored formalization** in Lean 4 or Isabelle/HOL with the pinned prover environments.
3. **Re-run the experiment** with new model calls through OpenRouter. This is paid.

## Layout

| Path | What it is |
|---|---|
| `finalreportdec14/` | The report: `report.tex`, `report.pdf`, `references.bib`, the SPAR class, and `make_numbers.py`, which writes `generated/` (every number, table and figure). |
| `finalexp/` | The experiment, described below. |
| `harness/` | Shared infrastructure, described below. |
| `run_final.sh` | Launcher for every stage: `rehearse`, `balance`, the paid stages, and `analyze`. |
| `sources/` | The frozen source documents and the T1 norm schema, with `SHA256SUMS`. |
| `finaldec13/data/` | All stored results, described below. |
| `finaldec13/runs/<stage>.tar.gz` | Raw per-call logs: every request, response and prover message. `main` is split into three parts; extract all three into the same folder. |
| `finaldec13/writeup/` | Machine-made analysis (`report.md`, `results.json`) and the run summary. |
| `finaldec13/run_history.jsonl` | One line per stage invocation. |
| `experiments/spend.jsonl` | The spending ledger: one line per paid call, with its cost. |
| `envs/` | Prover environment recipe: the pins and setup script, not the environments themselves. |
| `MANIFEST.sha256` | Checksums of every file in this artifact. |

`finalexp/` contains:
- the cold protocol and the techniques (`cold.py`);
- stages and the cross-assignment guard (`main.py`);
- model ids, sampling settings and spending caps (`config.py`);
- the T1 items and three-way scale (`items.py`);
- the back-translation judge stage (`btjudge.py`);
- analysis (`analyze.py`).

`harness/` contains:
- the proof checker for Lean and Isabelle (`check.py`);
- the LLM client with cache (`llm.py`);
- the hard spending cap (`budget.py`);
- key handling (`keys.py`);
- the synthetic norm generator and its reference evaluator (`normsynth.py`, `nv08.py`);
- the Lean libraries (`provers/lean_shallow`);
- prompts and tests.

`finaldec13/data/` contains:
- `t1_tasks.jsonl`: the 70 synthetic items, with gold answers;
- `t3_chunks.json`: the 54 document chunks;
- `t3_reference.jsonl`: the units, the situations and the five-voter reference;
- `calibration.jsonl`: the reference procedure on T1;
- `candidates_<stage>.jsonl`: every formalization, its checker verdict, its probe, and the scored outcome of each situation.

Only the runs that the report uses are included. Comments in the code refer to internal design-log entries as `D-<n>`.

The response caches (`cache.sqlite`, 221 MB; `prover_cache.sqlite`, 54 MB) are not included. Every model response they hold is also in `finaldec13/runs/*.tar.gz`.

## 1. Recompute the report (offline, free)

```bash
cd finalreportdec14
python3 make_numbers.py          # reads ../finaldec13; writes generated/ (standard library only)
latexmk -pdf report.tex
```

`generated/numbers_dump.json` lists every value with its uncertainty interval. These are 2000 cluster-bootstrap resamples over items, with seed 13, so they are exactly reproducible.

`./run_final.sh analyze` rebuilds the longer machine-made analysis in `finaldec13/writeup/` from the same data. It needs the Python environment (step 2).

## 2. Prover and Python environments

The pinned versions are in `envs/versions.json`:

| Component | Version |
|---|---|
| Lean | `leanprover/lean4:v4.35.0` |
| Mathlib | `56a0058` (v4.35.0) |
| CSLib | `0b1e368` |
| Isabelle | Isabelle2025-2 |
| LogiKEy | `75cccf2` |

Build the environments into `envs/` with:

```bash
export ISABELLE_BIN=/Applications/Isabelle2025-2.app/bin/isabelle   # or wherever Isabelle is installed
sh envs/setup.sh             # Python 3.11 env, Lean + Mathlib + CSLib (slow the first time), LogiKEy session
envs/conda/bin/python -m pytest harness/tests     # offline tests, including the stub pipeline
./run_final.sh rehearse      # every stage end to end with stand-in models: no key, no cost
```

## 3. Re-running paid stages

The OpenRouter key is typed at a hidden prompt. It stays in memory and is never written to disk. Every stage has a hard cap, recorded in `finalexp/config.py`, and the total cap over all stages is $280. Finished calls are cached, so an interrupted stage can be restarted for free.

The stages behind the report are run in this order:

```bash
./run_final.sh balance        # checks the key and shows the balance; no model calls
./run_final.sh difficulty     # GPT-6.2-sol on one T1 item per phenomenon (a calibration of item difficulty)
./run_final.sh reference      # segment the documents; units, situations, the five-voter reference
DEADLINE=9 ./run_final.sh main     # T1 + both documents, 7 techniques, Lean + Isabelle (the bulk of the cost)
./run_final.sh ladder         # the aid ladder (Qwen, T1)
./run_final.sh sol_rest       # GPT-6.2-sol on the rest of Claude's constitution
./run_final.sh t3_tags        # deontic-feature tags for the document sentences (A6 on the documents)
./run_final.sh analyze        # free
```

The full run, including small test runs, cost just under $100 in model calls.

Two further stages are implemented but were not run for the report: `ladder_docs` (the aid ladder on the documents) and `bt_judge` (the back-translation judge on the documents). Isabelle uses every core by default; set `ISA_THREADS=1 ISA_PARALLEL=1` to keep the prover load low on a laptop.

One rule is enforced in code, by `finalexp/main.py:check_assignment`, before any call is made: **no model formalizes its own developer's document.** GPT models never formalize the OpenAI Model Spec, and Claude models never formalize Claude's constitution.

Model outputs are sampled at temperature 0.8, so a re-run will not reproduce individual formalizations. The stored outputs are the record. The protocol, prompts and scoring are fixed.

## Notes

- The source documents (`sources/constitution.pdf`, `sources/model_spec.md`) are copies of documents published by Anthropic and OpenAI. They are included so that the SHA-256-pinned inputs can be verified, and they remain under their publishers' terms.
- Local absolute paths were replaced with relative ones when this artifact was built (`package_gitpost.py` in the original project). The build also checks that no API key appears anywhere in the artifact.
