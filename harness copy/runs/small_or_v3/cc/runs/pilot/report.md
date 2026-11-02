# Round-trip results: pilot

18 items, 246 candidates. Scores compare the back-translation with the reference sentence.

## By target and condition (all candidates)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 18 | 1.00 | 1.00 | 0.00 | 0.14 | 0.18 | – | – | 0.51 | 0.56 |
| isabelle | direct | 18 | 0.78 | 1.00 | 0.00 | 0.58 | 0.30 | – | – | 0.39 | 0.71 |
| isabelle | direct_fewshot | 18 | 0.94 | 1.00 | 0.00 | 0.52 | 0.25 | – | – | 0.44 | 0.62 |
| isabelle | schema | 14 | 0.79 | 1.00 | 0.00 | 0.44 | 0.21 | – | – | 0.48 | 0.69 |
| isabelle | direct_refine | 18 | 0.89 | 1.00 | 0.44 | 0.56 | 0.29 | – | – | 0.39 | 0.76 |
| isabelle | schema_refine | 14 | 0.86 | 1.00 | 0.50 | 0.44 | 0.21 | – | – | 0.44 | 0.69 |
| lean | oracle | 18 | 1.00 | 1.00 | 0.00 | 0.14 | 0.18 | – | – | 0.56 | 0.56 |
| lean | direct | 18 | 0.28 | 1.00 | 0.00 | 0.50 | 0.27 | – | – | 0.49 | 0.56 |
| lean | direct_fewshot | 18 | 0.78 | 1.00 | 0.00 | 0.45 | 0.24 | – | – | 0.45 | 0.67 |
| lean | schema | 14 | 0.29 | 1.00 | 0.00 | 0.11 | 0.23 | – | – | 0.57 | 0.64 |
| lean | direct_refine | 18 | 0.33 | 1.00 | 2.06 | 0.41 | 0.25 | – | – | 0.52 | 0.61 |
| lean | schema_refine | 14 | 0.29 | 1.00 | 2.14 | 0.11 | 0.24 | – | – | 0.53 | 0.64 |

## Only candidates that compiled

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 18 | 1.00 | 1.00 | 0.00 | 0.14 | 0.18 | – | – | 0.51 | 0.56 |
| isabelle | direct | 14 | 1.00 | 1.00 | 0.00 | 0.66 | 0.30 | – | – | 0.33 | 0.77 |
| isabelle | direct_fewshot | 17 | 1.00 | 1.00 | 0.00 | 0.51 | 0.24 | – | – | 0.46 | 0.60 |
| isabelle | schema | 11 | 1.00 | 1.00 | 0.00 | 0.37 | 0.21 | – | – | 0.47 | 0.70 |
| isabelle | direct_refine | 16 | 1.00 | 1.00 | 0.12 | 0.61 | 0.29 | – | – | 0.39 | 0.73 |
| isabelle | schema_refine | 12 | 1.00 | 1.00 | 0.08 | 0.40 | 0.20 | – | – | 0.46 | 0.73 |
| lean | oracle | 18 | 1.00 | 1.00 | 0.00 | 0.14 | 0.18 | – | – | 0.56 | 0.56 |
| lean | direct | 5 | 1.00 | 1.00 | 0.00 | 0.47 | 0.22 | – | – | 0.54 | 0.40 |
| lean | direct_fewshot | 14 | 1.00 | 1.00 | 0.00 | 0.37 | 0.23 | – | – | 0.46 | 0.64 |
| lean | schema | 4 | 1.00 | 1.00 | 0.00 | 0.08 | 0.19 | – | – | 0.30 | 1.00 |
| lean | direct_refine | 6 | 1.00 | 1.00 | 0.17 | 0.50 | 0.22 | – | – | 0.49 | 0.50 |
| lean | schema_refine | 4 | 1.00 | 1.00 | 0.00 | 0.08 | 0.19 | – | – | 0.30 | 1.00 |

## By document

| doc | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| claude_constitution | oracle | 36 | 1.00 | 1.00 | 0.00 | 0.14 | 0.18 | – | – | 0.53 | 0.56 |
| claude_constitution | direct | 36 | 0.53 | 1.00 | 0.00 | 0.54 | 0.28 | – | – | 0.44 | 0.64 |
| claude_constitution | direct_fewshot | 36 | 0.86 | 1.00 | 0.00 | 0.49 | 0.24 | – | – | 0.45 | 0.65 |
| claude_constitution | schema | 28 | 0.54 | 1.00 | 0.00 | 0.27 | 0.22 | – | – | 0.53 | 0.67 |
| claude_constitution | direct_refine | 36 | 0.61 | 1.00 | 1.25 | 0.49 | 0.27 | – | – | 0.45 | 0.69 |
| claude_constitution | schema_refine | 28 | 0.57 | 1.00 | 1.32 | 0.27 | 0.22 | – | – | 0.49 | 0.67 |

## Mutation controls (should score below oracle)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 18 | 1.00 | 1.00 | 0.00 | 0.14 | 0.18 | – | – | 0.51 | 0.56 |
| isabelle | mut_drop_condition | 8 | 1.00 | 1.00 | 0.00 | 0.31 | 0.15 | – | – | 0.30 | 1.00 |
| isabelle | mut_drop_exception | 1 | 1.00 | 1.00 | 0.00 | 0.50 | 0.21 | – | – | 0.60 | 1.00 |
| isabelle | mut_flip_force | 14 | 1.00 | 1.00 | 0.00 | 0.18 | 0.19 | – | – | 0.35 | 0.79 |
| lean | oracle | 18 | 1.00 | 1.00 | 0.00 | 0.14 | 0.18 | – | – | 0.56 | 0.56 |
| lean | mut_drop_condition | 8 | 1.00 | 1.00 | 0.00 | 0.31 | 0.14 | – | – | 0.46 | 0.75 |
| lean | mut_drop_exception | 1 | 1.00 | 1.00 | 0.00 | 0.50 | 0.22 | – | – | 0.60 | 1.00 |
| lean | mut_flip_force | 14 | 1.00 | 1.00 | 0.00 | 0.18 | 0.18 | – | – | 0.21 | 1.00 |

Columns: compile ok = share passing the prover with no banned constructs; witness = nonvacuity theorem present; off-vocab = share of declared names outside the shared vocabulary; NLI both = min of the two entailment directions; slot match = share of reference slots the judge marks as matched; critical err = wrong force, dropped/inverted exception or wrong bearer.
