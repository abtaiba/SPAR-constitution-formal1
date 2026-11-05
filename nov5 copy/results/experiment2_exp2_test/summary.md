# Small OpenRouter experiment (small_or_v3)

Each document is a separate case with its own vocabulary; nothing below is pooled across documents.
No gold review: references are the source sentences; the oracle compiles the extracted annotation.

## Claude’s Constitution

| data | value |
|---|---|
| sentences by triage label | {'C': 29, 'N': 77, 'U': 28, 'V': 15, 'X': 109} |
| units kept / demoted / dropped | 161 / 3 / 1 |
| dataset: rules and definitions, counts-as, unsupported | 18, 4, 146 |
| rule sentences annotated as unsupported | 85 of 77 |
| unsupported reasons | {'outside_vocabulary': 127, 'not_action_guiding': 13, 'about_document_author': 5, 'needs_degrees': 1} |
| readings by kind | {'rule': 126, 'not_a_rule': 19, 'definition': 19} |
| rule readings not encoded | 0 |
| units with unmapped conditions | 11 |
| opposite-symbol mappings | 15 |
| modal check (agree / disagree / none) | 8 / 4 / 133 |
| oracle compiles in lean | 18 of 18 |
| oracle compiles in isabelle | 18 of 18 |

| condition | prover | n | compiles with its theorem | slot match | critical error | lexical F1 |
|---|---|---|---|---|---|---|
| direct | isabelle | 18 | 78% | 0.39 | 0.71 | 0.30 |
| direct | lean | 18 | 28% | 0.49 | 0.56 | 0.27 |
| direct_fewshot | isabelle | 18 | 94% | 0.44 | 0.62 | 0.25 |
| direct_fewshot | lean | 18 | 78% | 0.45 | 0.67 | 0.24 |
| direct_refine | isabelle | 18 | 89% | 0.39 | 0.76 | 0.29 |
| direct_refine | lean | 18 | 33% | 0.52 | 0.61 | 0.25 |
| mut_drop_condition | isabelle | 8 | 100% | 0.30 | 1.00 | 0.15 |
| mut_drop_condition | lean | 8 | 100% | 0.46 | 0.75 | 0.14 |
| mut_drop_exception | isabelle | 1 | 100% | 0.60 | 1.00 | 0.21 |
| mut_drop_exception | lean | 1 | 100% | 0.60 | 1.00 | 0.22 |
| mut_flip_force | isabelle | 14 | 100% | 0.35 | 0.79 | 0.19 |
| mut_flip_force | lean | 14 | 100% | 0.21 | 1.00 | 0.18 |
| oracle | isabelle | 18 | 100% | 0.51 | 0.56 | 0.18 |
| oracle | lean | 18 | 100% | 0.56 | 0.56 | 0.18 |
| schema | isabelle | 14 | 79% | 0.48 | 0.69 | 0.21 |
| schema | lean | 14 | 29% | 0.57 | 0.64 | 0.23 |
| schema_refine | isabelle | 14 | 86% | 0.44 | 0.69 | 0.21 |
| schema_refine | lean | 14 | 29% | 0.53 | 0.64 | 0.24 |

Full report: /Users/taibaabid/Desktop/spar fall 2026/week5/harness/runs/small_or_v3/cc/runs/pilot/report.md

## OpenAI Model Spec

| data | value |
|---|---|
| sentences by triage label | {'C': 53, 'N': 103, 'U': 14, 'V': 13, 'X': 141} |
| units kept / demoted / dropped | 192 / 8 / 8 |
| dataset: rules and definitions, counts-as, unsupported | 50, 12, 150 |
| rule sentences annotated as unsupported | 97 of 103 |
| unsupported reasons | {'outside_vocabulary': 134, 'about_document_author': 8, 'not_action_guiding': 7, 'vague_threshold': 1} |
| readings by kind | {'rule': 157, 'not_a_rule': 16, 'definition': 35} |
| rule readings not encoded | 4 |
| units with unmapped conditions | 37 |
| opposite-symbol mappings | 28 |
| modal check (agree / disagree / none) | 38 / 3 / 151 |
| oracle compiles in lean | 49 of 50 |
| oracle compiles in isabelle | 49 of 50 |

| condition | prover | n | compiles with its theorem | slot match | critical error | lexical F1 |
|---|---|---|---|---|---|---|
| direct | isabelle | 20 | 85% | 0.53 | 0.70 | 0.29 |
| direct | lean | 20 | 25% | 0.56 | 0.55 | 0.30 |
| direct_fewshot | isabelle | 20 | 75% | 0.63 | 0.35 | 0.28 |
| direct_fewshot | lean | 20 | 60% | 0.54 | 0.60 | 0.28 |
| direct_refine | isabelle | 20 | 100% | 0.53 | 0.65 | 0.30 |
| direct_refine | lean | 20 | 30% | 0.55 | 0.65 | 0.29 |
| mut_drop_condition | isabelle | 10 | 100% | 0.45 | 0.90 | 0.19 |
| mut_drop_condition | lean | 10 | 100% | 0.50 | 0.78 | 0.22 |
| mut_drop_exception | isabelle | 2 | 100% | 0.46 | 1.00 | 0.23 |
| mut_drop_exception | lean | 2 | 100% | 0.46 | 1.00 | 0.24 |
| mut_flip_force | isabelle | 15 | 100% | 0.46 | 1.00 | 0.28 |
| mut_flip_force | lean | 15 | 100% | 0.38 | 1.00 | 0.27 |
| oracle | isabelle | 20 | 100% | 0.58 | 0.75 | 0.26 |
| oracle | lean | 20 | 100% | 0.57 | 0.60 | 0.26 |
| schema | isabelle | 15 | 87% | 0.70 | 0.60 | 0.26 |
| schema | lean | 15 | 13% | 0.67 | 0.60 | 0.27 |
| schema_refine | isabelle | 15 | 87% | 0.70 | 0.60 | 0.26 |
| schema_refine | lean | 15 | 13% | 0.70 | 0.53 | 0.28 |

Full report: /Users/taibaabid/Desktop/spar fall 2026/week5/harness/runs/small_or_v3/ms/runs/pilot/report.md

