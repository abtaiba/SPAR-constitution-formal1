# Round-trip results: pilot

20 items, 292 candidates. Scores compare the back-translation with the reference sentence.

## By target and condition (all candidates)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.07 | 0.18 | – | – | 0.38 | 0.80 |
| isabelle | direct | 20 | 0.55 | 1.00 | 0.00 | 0.70 | 0.32 | – | – | 0.40 | 0.85 |
| isabelle | direct_fewshot | 20 | 0.95 | 1.00 | 0.00 | 0.60 | 0.26 | – | – | 0.40 | 0.80 |
| isabelle | schema | 17 | 0.76 | 1.00 | 0.00 | 0.25 | 0.21 | – | – | 0.43 | 0.88 |
| isabelle | direct_refine | 20 | 0.85 | 1.00 | 0.95 | 0.67 | 0.30 | – | – | 0.40 | 0.80 |
| isabelle | schema_refine | 17 | 0.88 | 1.00 | 0.65 | 0.22 | 0.22 | – | – | 0.41 | 0.88 |
| lean | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.07 | 0.19 | – | – | 0.50 | 0.65 |
| lean | direct | 20 | 0.10 | 1.00 | 0.00 | 0.50 | 0.30 | – | – | 0.42 | 0.80 |
| lean | direct_fewshot | 20 | 0.50 | 1.00 | 0.00 | 0.53 | 0.29 | – | – | 0.49 | 0.70 |
| lean | schema | 17 | 0.06 | 1.00 | 0.00 | 0.03 | 0.20 | – | – | 0.43 | 0.76 |
| lean | direct_refine | 20 | 0.15 | 1.00 | 2.60 | 0.23 | 0.28 | – | – | 0.33 | 0.84 |
| lean | schema_refine | 17 | 0.06 | 1.00 | 2.82 | 0.00 | 0.20 | – | – | 0.44 | 0.65 |

## Only candidates that compiled

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.07 | 0.18 | – | – | 0.38 | 0.80 |
| isabelle | direct | 11 | 1.00 | 1.00 | 0.00 | 0.66 | 0.32 | – | – | 0.45 | 0.91 |
| isabelle | direct_fewshot | 19 | 1.00 | 1.00 | 0.00 | 0.61 | 0.26 | – | – | 0.40 | 0.79 |
| isabelle | schema | 13 | 1.00 | 1.00 | 0.00 | 0.25 | 0.21 | – | – | 0.40 | 0.92 |
| isabelle | direct_refine | 17 | 1.00 | 1.00 | 0.59 | 0.68 | 0.30 | – | – | 0.42 | 0.82 |
| isabelle | schema_refine | 15 | 1.00 | 1.00 | 0.33 | 0.25 | 0.23 | – | – | 0.42 | 0.87 |
| lean | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.07 | 0.19 | – | – | 0.50 | 0.65 |
| lean | direct | 2 | 1.00 | 1.00 | 0.00 | 0.33 | 0.22 | – | – | 0.78 | 0.50 |
| lean | direct_fewshot | 10 | 1.00 | 1.00 | 0.00 | 0.40 | 0.25 | – | – | 0.52 | 0.70 |
| lean | schema | 1 | 1.00 | 1.00 | 0.00 | 0.00 | 0.26 | – | – | 0.25 | 1.00 |
| lean | direct_refine | 3 | 1.00 | 1.00 | 0.33 | 0.22 | 0.24 | – | – | 0.52 | 0.33 |
| lean | schema_refine | 1 | 1.00 | 1.00 | 0.00 | 0.00 | 0.26 | – | – | 0.25 | 1.00 |

## By document

| doc | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| claude_constitution | oracle | 40 | 1.00 | 1.00 | 0.00 | 0.07 | 0.18 | – | – | 0.44 | 0.72 |
| claude_constitution | direct | 40 | 0.33 | 1.00 | 0.00 | 0.60 | 0.31 | – | – | 0.41 | 0.82 |
| claude_constitution | direct_fewshot | 40 | 0.72 | 1.00 | 0.00 | 0.56 | 0.28 | – | – | 0.45 | 0.75 |
| claude_constitution | schema | 34 | 0.41 | 1.00 | 0.00 | 0.14 | 0.20 | – | – | 0.43 | 0.82 |
| claude_constitution | direct_refine | 40 | 0.50 | 1.00 | 1.77 | 0.45 | 0.29 | – | – | 0.37 | 0.82 |
| claude_constitution | schema_refine | 34 | 0.47 | 1.00 | 1.74 | 0.11 | 0.21 | – | – | 0.42 | 0.76 |

## Mutation controls (should score below oracle)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| isabelle | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.07 | 0.18 | – | – | 0.38 | 0.80 |
| isabelle | mut_drop_condition | 13 | 1.00 | 1.00 | 0.00 | 0.38 | 0.17 | – | – | 0.35 | 0.92 |
| isabelle | mut_drop_exception | 2 | 1.00 | 1.00 | 0.00 | 0.25 | 0.17 | – | – | 0.35 | 1.00 |
| isabelle | mut_flip_force | 17 | 1.00 | 1.00 | 0.00 | 0.09 | 0.17 | – | – | 0.34 | 1.00 |
| lean | oracle | 20 | 1.00 | 1.00 | 0.00 | 0.07 | 0.19 | – | – | 0.50 | 0.65 |
| lean | mut_drop_condition | 13 | 1.00 | 1.00 | 0.00 | 0.38 | 0.17 | – | – | 0.45 | 0.69 |
| lean | mut_drop_exception | 2 | 1.00 | 1.00 | 0.00 | 0.25 | 0.18 | – | – | 0.35 | 1.00 |
| lean | mut_flip_force | 17 | 1.00 | 1.00 | 0.00 | 0.09 | 0.16 | – | – | 0.33 | 1.00 |

Columns: compile ok = share passing the prover with no banned constructs; witness = nonvacuity theorem present; off-vocab = share of declared names outside the shared vocabulary; NLI both = min of the two entailment directions; slot match = share of reference slots the judge marks as matched; critical err = wrong force, dropped/inverted exception or wrong bearer.
