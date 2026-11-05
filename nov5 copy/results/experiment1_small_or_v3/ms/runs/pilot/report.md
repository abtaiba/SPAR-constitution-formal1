# Round-trip results: pilot

20 items, 274 candidates. Scores compare the back-translation with the reference sentence.

## By target and condition (all candidates)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.10 | 0.26 | – | – | 0.58 | 0.75 |
| isabelle | direct | 20 | 0.85 | 1.00 | 0.00 | 0.47 | 0.29 | – | – | 0.53 | 0.70 |
| isabelle | direct_fewshot | 20 | 0.75 | 1.00 | 0.00 | 0.36 | 0.28 | – | – | 0.63 | 0.35 |
| isabelle | schema | 15 | 0.87 | 1.00 | 0.00 | 0.28 | 0.26 | – | – | 0.70 | 0.60 |
| isabelle | direct_refine | 20 | 1.00 | 1.00 | 0.30 | 0.44 | 0.30 | – | – | 0.53 | 0.65 |
| isabelle | schema_refine | 15 | 0.87 | 1.00 | 0.40 | 0.28 | 0.26 | – | – | 0.70 | 0.60 |
| lean | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.10 | 0.26 | – | – | 0.57 | 0.60 |
| lean | direct | 20 | 0.25 | 1.00 | 0.00 | 0.27 | 0.30 | – | – | 0.56 | 0.55 |
| lean | direct_fewshot | 20 | 0.60 | 1.00 | 0.00 | 0.17 | 0.28 | – | – | 0.54 | 0.60 |
| lean | schema | 15 | 0.13 | 1.00 | 0.00 | 0.08 | 0.27 | – | – | 0.67 | 0.60 |
| lean | direct_refine | 20 | 0.30 | 1.00 | 2.25 | 0.20 | 0.29 | – | – | 0.55 | 0.65 |
| lean | schema_refine | 15 | 0.13 | 1.00 | 2.60 | 0.03 | 0.28 | – | – | 0.70 | 0.53 |

## Only candidates that compiled

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.10 | 0.26 | – | – | 0.58 | 0.75 |
| isabelle | direct | 17 | 1.00 | 1.00 | 0.00 | 0.45 | 0.29 | – | – | 0.53 | 0.71 |
| isabelle | direct_fewshot | 15 | 1.00 | 1.00 | 0.00 | 0.30 | 0.28 | – | – | 0.67 | 0.33 |
| isabelle | schema | 13 | 1.00 | 1.00 | 0.00 | 0.33 | 0.27 | – | – | 0.65 | 0.69 |
| isabelle | direct_refine | 20 | 1.00 | 1.00 | 0.30 | 0.44 | 0.30 | – | – | 0.53 | 0.65 |
| isabelle | schema_refine | 13 | 1.00 | 1.00 | 0.00 | 0.33 | 0.27 | – | – | 0.65 | 0.69 |
| lean | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.10 | 0.26 | – | – | 0.57 | 0.60 |
| lean | direct | 5 | 1.00 | 1.00 | 0.00 | 0.20 | 0.23 | – | – | 0.52 | 0.60 |
| lean | direct_fewshot | 12 | 1.00 | 1.00 | 0.00 | 0.08 | 0.31 | – | – | 0.59 | 0.50 |
| lean | schema | 2 | 1.00 | 1.00 | 0.00 | 0.00 | 0.15 | – | – | 0.63 | 1.00 |
| lean | direct_refine | 6 | 1.00 | 1.00 | 0.50 | 0.17 | 0.24 | – | – | 0.60 | 0.50 |
| lean | schema_refine | 2 | 1.00 | 1.00 | 0.00 | 0.00 | 0.15 | – | – | 0.63 | 1.00 |

## By document

| doc | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| openai_model_spec | oracle | 40 | 1.00 | 1.00 | 0.00 | 0.10 | 0.26 | – | – | 0.57 | 0.68 |
| openai_model_spec | direct | 40 | 0.55 | 1.00 | 0.00 | 0.37 | 0.30 | – | – | 0.54 | 0.62 |
| openai_model_spec | direct_fewshot | 40 | 0.68 | 1.00 | 0.00 | 0.26 | 0.28 | – | – | 0.59 | 0.47 |
| openai_model_spec | schema | 30 | 0.50 | 1.00 | 0.00 | 0.18 | 0.27 | – | – | 0.68 | 0.60 |
| openai_model_spec | direct_refine | 40 | 0.65 | 1.00 | 1.27 | 0.32 | 0.30 | – | – | 0.54 | 0.65 |
| openai_model_spec | schema_refine | 30 | 0.50 | 1.00 | 1.50 | 0.16 | 0.27 | – | – | 0.70 | 0.57 |

## Mutation controls (should score below oracle)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.10 | 0.26 | – | – | 0.58 | 0.75 |
| isabelle | mut_drop_condition | 10 | 1.00 | 1.00 | 0.00 | 0.40 | 0.19 | – | – | 0.46 | 0.90 |
| isabelle | mut_drop_exception | 2 | 1.00 | 1.00 | 0.00 | 0.25 | 0.23 | – | – | 0.46 | 1.00 |
| isabelle | mut_flip_force | 15 | 1.00 | 1.00 | 0.00 | 0.13 | 0.28 | – | – | 0.46 | 1.00 |
| lean | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.10 | 0.26 | – | – | 0.57 | 0.60 |
| lean | mut_drop_condition | 10 | 1.00 | 1.00 | 0.00 | 0.40 | 0.22 | – | – | 0.50 | 0.78 |
| lean | mut_drop_exception | 2 | 1.00 | 1.00 | 0.00 | 0.25 | 0.24 | – | – | 0.46 | 1.00 |
| lean | mut_flip_force | 15 | 1.00 | 1.00 | 0.00 | 0.13 | 0.27 | – | – | 0.38 | 1.00 |

Columns: compile ok = share passing the prover with no banned constructs; witness = nonvacuity theorem present; off-vocab = share of declared names outside the shared vocabulary; NLI both = min of the two entailment directions; slot match = share of reference slots the judge marks as matched; critical err = wrong force, dropped/inverted exception or wrong bearer.
