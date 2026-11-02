# Round-trip results: pilot

20 items, 264 candidates. Scores compare the back-translation with the reference sentence.

## By target and condition (all candidates)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.12 | 0.18 | – | – | 0.47 | 0.80 |
| isabelle | direct | 20 | 0.90 | 1.00 | 0.00 | 0.59 | 0.25 | – | – | 0.47 | 0.58 |
| isabelle | direct_fewshot | 20 | 0.65 | 1.00 | 0.00 | 0.41 | 0.25 | – | – | 0.45 | 0.60 |
| isabelle | schema | 14 | 1.00 | 1.00 | 0.00 | 0.33 | 0.24 | – | – | 0.54 | 0.64 |
| isabelle | direct_refine | 20 | 1.00 | 1.00 | 0.15 | 0.58 | 0.25 | – | – | 0.47 | 0.60 |
| isabelle | schema_refine | 14 | 1.00 | 1.00 | 0.00 | 0.33 | 0.24 | – | – | 0.54 | 0.64 |
| lean | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.12 | 0.19 | – | – | 0.46 | 0.55 |
| lean | direct | 20 | 0.15 | 1.00 | 0.00 | 0.48 | 0.27 | – | – | 0.46 | 0.65 |
| lean | direct_fewshot | 20 | 0.60 | 1.00 | 0.00 | 0.24 | 0.24 | – | – | 0.46 | 0.60 |
| lean | schema | 14 | 0.29 | 1.00 | 0.00 | 0.07 | 0.26 | – | – | 0.45 | 0.79 |
| lean | direct_refine | 20 | 0.20 | 1.00 | 2.55 | 0.32 | 0.25 | – | – | 0.52 | 0.68 |
| lean | schema_refine | 14 | 0.43 | 1.00 | 2.07 | 0.07 | 0.26 | – | – | 0.48 | 0.86 |

## Only candidates that compiled

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.12 | 0.18 | – | – | 0.47 | 0.80 |
| isabelle | direct | 18 | 1.00 | 1.00 | 0.00 | 0.63 | 0.26 | – | – | 0.50 | 0.56 |
| isabelle | direct_fewshot | 13 | 1.00 | 1.00 | 0.00 | 0.45 | 0.26 | – | – | 0.43 | 0.62 |
| isabelle | schema | 14 | 1.00 | 1.00 | 0.00 | 0.33 | 0.24 | – | – | 0.54 | 0.64 |
| isabelle | direct_refine | 20 | 1.00 | 1.00 | 0.15 | 0.58 | 0.25 | – | – | 0.47 | 0.60 |
| isabelle | schema_refine | 14 | 1.00 | 1.00 | 0.00 | 0.33 | 0.24 | – | – | 0.54 | 0.64 |
| lean | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.12 | 0.19 | – | – | 0.46 | 0.55 |
| lean | direct | 3 | 1.00 | 1.00 | 0.00 | 0.39 | 0.34 | – | – | 0.56 | 0.67 |
| lean | direct_fewshot | 12 | 1.00 | 1.00 | 0.00 | 0.12 | 0.24 | – | – | 0.41 | 0.75 |
| lean | schema | 4 | 1.00 | 1.00 | 0.00 | 0.12 | 0.29 | – | – | 0.33 | 1.00 |
| lean | direct_refine | 4 | 1.00 | 1.00 | 0.75 | 0.29 | 0.33 | – | – | 0.52 | 0.75 |
| lean | schema_refine | 6 | 1.00 | 1.00 | 0.83 | 0.08 | 0.26 | – | – | 0.41 | 1.00 |

## By document

| doc | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| openai_model_spec | oracle | 40 | 1.00 | 1.00 | 0.00 | 0.12 | 0.18 | – | – | 0.46 | 0.68 |
| openai_model_spec | direct | 40 | 0.53 | 1.00 | 0.00 | 0.54 | 0.26 | – | – | 0.46 | 0.62 |
| openai_model_spec | direct_fewshot | 40 | 0.62 | 1.00 | 0.00 | 0.32 | 0.25 | – | – | 0.45 | 0.60 |
| openai_model_spec | schema | 28 | 0.64 | 1.00 | 0.00 | 0.20 | 0.25 | – | – | 0.50 | 0.71 |
| openai_model_spec | direct_refine | 40 | 0.60 | 1.00 | 1.35 | 0.45 | 0.25 | – | – | 0.49 | 0.64 |
| openai_model_spec | schema_refine | 28 | 0.71 | 1.00 | 1.04 | 0.20 | 0.25 | – | – | 0.51 | 0.75 |

## Mutation controls (should score below oracle)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.12 | 0.18 | – | – | 0.47 | 0.80 |
| isabelle | mut_drop_condition | 9 | 1.00 | 1.00 | 0.00 | 0.44 | 0.13 | – | – | 0.42 | 1.00 |
| isabelle | mut_drop_exception | 1 | 1.00 | 1.00 | 0.00 | 0.00 | 0.32 | – | – | 0.40 | 1.00 |
| isabelle | mut_flip_force | 14 | 1.00 | 1.00 | 0.00 | 0.18 | 0.17 | – | – | 0.37 | 1.00 |
| lean | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.12 | 0.19 | – | – | 0.46 | 0.55 |
| lean | mut_drop_condition | 9 | 1.00 | 1.00 | 0.00 | 0.44 | 0.18 | – | – | 0.43 | 1.00 |
| lean | mut_drop_exception | 1 | 1.00 | 1.00 | 0.00 | 0.00 | 0.33 | – | – | 0.40 | 1.00 |
| lean | mut_flip_force | 14 | 1.00 | 1.00 | 0.00 | 0.18 | 0.20 | – | – | 0.39 | 1.00 |

Columns: compile ok = share passing the prover with no banned constructs; witness = nonvacuity theorem present; off-vocab = share of declared names outside the shared vocabulary; NLI both = min of the two entailment directions; slot match = share of reference slots the judge marks as matched; critical err = wrong force, dropped/inverted exception or wrong bearer.
