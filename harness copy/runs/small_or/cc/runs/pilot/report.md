# Round-trip results: pilot

2 items, 14 candidates. Scores compare the back-translation with the reference sentence.

## By target and condition (all candidates)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lean | oracle | 2 | 1.00 | 1.00 | 0.00 | 0.50 | 0.18 | – | – | 0.67 | 0.00 |
| lean | direct | 2 | 0.00 | 1.00 | 0.00 | 0.33 | 0.21 | – | – | 0.67 | 0.50 |
| lean | direct_fewshot | 2 | 0.00 | 1.00 | 0.00 | 0.33 | 0.21 | – | – | 0.67 | 0.50 |
| lean | schema | 2 | 0.00 | 1.00 | 0.00 | 0.25 | 0.15 | – | – | 0.67 | 0.00 |
| lean | direct_refine | 2 | 0.00 | 1.00 | 3.00 | 0.33 | 0.21 | – | – | 0.67 | 0.50 |
| lean | schema_refine | 2 | 0.00 | 1.00 | 3.00 | 0.25 | 0.14 | – | – | 0.67 | 0.00 |

## Only candidates that compiled

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lean | oracle | 2 | 1.00 | 1.00 | 0.00 | 0.50 | 0.18 | – | – | 0.67 | 0.00 |

## By document

| doc | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| claude_constitution | oracle | 2 | 1.00 | 1.00 | 0.00 | 0.50 | 0.18 | – | – | 0.67 | 0.00 |
| claude_constitution | direct | 2 | 0.00 | 1.00 | 0.00 | 0.33 | 0.21 | – | – | 0.67 | 0.50 |
| claude_constitution | direct_fewshot | 2 | 0.00 | 1.00 | 0.00 | 0.33 | 0.21 | – | – | 0.67 | 0.50 |
| claude_constitution | schema | 2 | 0.00 | 1.00 | 0.00 | 0.25 | 0.15 | – | – | 0.67 | 0.00 |
| claude_constitution | direct_refine | 2 | 0.00 | 1.00 | 3.00 | 0.33 | 0.21 | – | – | 0.67 | 0.50 |
| claude_constitution | schema_refine | 2 | 0.00 | 1.00 | 3.00 | 0.25 | 0.14 | – | – | 0.67 | 0.00 |

## Mutation controls (should score below oracle)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lean | oracle | 2 | 1.00 | 1.00 | 0.00 | 0.50 | 0.18 | – | – | 0.67 | 0.00 |
| lean | mut_flip_force | 2 | 1.00 | 1.00 | 0.00 | 0.50 | 0.13 | – | – | 0.33 | 1.00 |

Columns: compile ok = share passing the prover with no banned constructs; witness = nonvacuity theorem present; off-vocab = share of declared names outside the shared vocabulary; NLI both = min of the two entailment directions; slot match = share of reference slots the judge marks as matched; critical err = wrong force, dropped/inverted exception or wrong bearer.
