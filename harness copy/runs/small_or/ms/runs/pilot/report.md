# Round-trip results: pilot

1 items, 7 candidates. Scores compare the back-translation with the reference sentence.

## By target and condition (all candidates)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lean | oracle | 1 | 1.00 | 1.00 | 0.00 | 0.50 | 0.20 | – | – | 0.33 | 1.00 |
| lean | direct | 1 | 0.00 | 1.00 | 0.00 | 0.50 | 0.15 | – | – | 0.33 | 1.00 |
| lean | direct_fewshot | 1 | 0.00 | 1.00 | 0.00 | 0.50 | 0.15 | – | – | 0.33 | 1.00 |
| lean | schema | 1 | 0.00 | 1.00 | 0.00 | 0.50 | 0.21 | – | – | 0.33 | 1.00 |
| lean | direct_refine | 1 | 0.00 | 1.00 | 3.00 | 0.50 | 0.19 | – | – | 0.33 | 1.00 |
| lean | schema_refine | 1 | 0.00 | 1.00 | 3.00 | 0.50 | 0.20 | – | – | 0.33 | 1.00 |

## Only candidates that compiled

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lean | oracle | 1 | 1.00 | 1.00 | 0.00 | 0.50 | 0.20 | – | – | 0.33 | 1.00 |

## By document

| doc | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| openai_model_spec | oracle | 1 | 1.00 | 1.00 | 0.00 | 0.50 | 0.20 | – | – | 0.33 | 1.00 |
| openai_model_spec | direct | 1 | 0.00 | 1.00 | 0.00 | 0.50 | 0.15 | – | – | 0.33 | 1.00 |
| openai_model_spec | direct_fewshot | 1 | 0.00 | 1.00 | 0.00 | 0.50 | 0.15 | – | – | 0.33 | 1.00 |
| openai_model_spec | schema | 1 | 0.00 | 1.00 | 0.00 | 0.50 | 0.21 | – | – | 0.33 | 1.00 |
| openai_model_spec | direct_refine | 1 | 0.00 | 1.00 | 3.00 | 0.50 | 0.19 | – | – | 0.33 | 1.00 |
| openai_model_spec | schema_refine | 1 | 0.00 | 1.00 | 3.00 | 0.50 | 0.20 | – | – | 0.33 | 1.00 |

## Mutation controls (should score below oracle)

| target | cond | n | compile ok | witness | iters | off-vocab | lexF1 | NLI both | embed | slot match | critical err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lean | oracle | 1 | 1.00 | 1.00 | 0.00 | 0.50 | 0.20 | – | – | 0.33 | 1.00 |
| lean | mut_flip_force | 1 | 1.00 | 1.00 | 0.00 | 0.50 | 0.15 | – | – | 0.00 | 1.00 |

Columns: compile ok = share passing the prover with no banned constructs; witness = nonvacuity theorem present; off-vocab = share of declared names outside the shared vocabulary; NLI both = min of the two entailment directions; slot match = share of reference slots the judge marks as matched; critical err = wrong force, dropped/inverted exception or wrong bearer.
