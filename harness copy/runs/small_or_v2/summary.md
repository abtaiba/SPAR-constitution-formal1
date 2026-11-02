# Small OpenRouter experiment (small_or_v2)

Each document is a separate case with its own vocabulary; nothing below is pooled across documents.
No gold review: references are the source sentences; the oracle compiles the extracted annotation.

## Claude’s Constitution

| data | value |
|---|---|
| sentences by triage label | {'C': 50, 'N': 93, 'U': 35, 'V': 18, 'X': 62} |
| units kept / demoted / dropped | 148 / 0 / 0 |
| dataset: rules and definitions, counts-as, unsupported | 46, 6, 102 |
| rule sentences annotated as unsupported | 48 of 93 |
| unsupported reasons | {'not_action_guiding': 82, 'outside_vocabulary': 15, 'vague_threshold': 2, 'about_document_author': 2, 'judgment_dependent': 1} |
| oracle compiles in lean | 46 of 46 |
| oracle compiles in isabelle | 46 of 46 |

| condition | prover | n | compiles with its theorem | slot match | critical error | lexical F1 |
|---|---|---|---|---|---|---|
| direct | isabelle | 20 | 55% | 0.40 | 0.85 | 0.32 |
| direct | lean | 20 | 10% | 0.42 | 0.80 | 0.30 |
| direct_fewshot | isabelle | 20 | 95% | 0.40 | 0.80 | 0.26 |
| direct_fewshot | lean | 20 | 50% | 0.49 | 0.70 | 0.29 |
| direct_refine | isabelle | 20 | 85% | 0.40 | 0.80 | 0.30 |
| direct_refine | lean | 20 | 15% | 0.33 | 0.84 | 0.28 |
| mut_drop_condition | isabelle | 13 | 100% | 0.35 | 0.92 | 0.17 |
| mut_drop_condition | lean | 13 | 100% | 0.45 | 0.69 | 0.17 |
| mut_drop_exception | isabelle | 2 | 100% | 0.35 | 1.00 | 0.17 |
| mut_drop_exception | lean | 2 | 100% | 0.35 | 1.00 | 0.18 |
| mut_flip_force | isabelle | 17 | 100% | 0.34 | 1.00 | 0.17 |
| mut_flip_force | lean | 17 | 100% | 0.33 | 1.00 | 0.16 |
| oracle | isabelle | 20 | 100% | 0.38 | 0.80 | 0.18 |
| oracle | lean | 20 | 100% | 0.50 | 0.65 | 0.19 |
| schema | isabelle | 17 | 76% | 0.43 | 0.88 | 0.21 |
| schema | lean | 17 | 6% | 0.43 | 0.76 | 0.20 |
| schema_refine | isabelle | 17 | 88% | 0.41 | 0.88 | 0.22 |
| schema_refine | lean | 17 | 6% | 0.44 | 0.65 | 0.20 |

Full report: /Users/taibaabid/Desktop/spar fall 2026/week5/harness/runs/small_or_v2/cc/runs/pilot/report.md

## OpenAI Model Spec

| data | value |
|---|---|
| sentences by triage label | {'C': 46, 'N': 125, 'U': 17, 'V': 8, 'X': 128} |
| units kept / demoted / dropped | 157 / 3 / 0 |
| dataset: rules and definitions, counts-as, unsupported | 107, 32, 53 |
| rule sentences annotated as unsupported | 27 of 125 |
| unsupported reasons | {'not_action_guiding': 26, 'outside_vocabulary': 25, 'about_document_author': 2} |
| oracle compiles in lean | 107 of 107 |
| oracle compiles in isabelle | 107 of 107 |

| condition | prover | n | compiles with its theorem | slot match | critical error | lexical F1 |
|---|---|---|---|---|---|---|
| direct | isabelle | 20 | 90% | 0.47 | 0.58 | 0.25 |
| direct | lean | 20 | 15% | 0.46 | 0.65 | 0.27 |
| direct_fewshot | isabelle | 20 | 65% | 0.45 | 0.60 | 0.25 |
| direct_fewshot | lean | 20 | 60% | 0.46 | 0.60 | 0.24 |
| direct_refine | isabelle | 20 | 100% | 0.47 | 0.60 | 0.25 |
| direct_refine | lean | 20 | 20% | 0.52 | 0.68 | 0.25 |
| mut_drop_condition | isabelle | 9 | 100% | 0.42 | 1.00 | 0.13 |
| mut_drop_condition | lean | 9 | 100% | 0.43 | 1.00 | 0.18 |
| mut_drop_exception | isabelle | 1 | 100% | 0.40 | 1.00 | 0.32 |
| mut_drop_exception | lean | 1 | 100% | 0.40 | 1.00 | 0.33 |
| mut_flip_force | isabelle | 14 | 100% | 0.37 | 1.00 | 0.17 |
| mut_flip_force | lean | 14 | 100% | 0.39 | 1.00 | 0.20 |
| oracle | isabelle | 20 | 100% | 0.47 | 0.80 | 0.18 |
| oracle | lean | 20 | 100% | 0.46 | 0.55 | 0.19 |
| schema | isabelle | 14 | 100% | 0.54 | 0.64 | 0.24 |
| schema | lean | 14 | 29% | 0.45 | 0.79 | 0.26 |
| schema_refine | isabelle | 14 | 100% | 0.54 | 0.64 | 0.24 |
| schema_refine | lean | 14 | 43% | 0.48 | 0.86 | 0.26 |

Full report: /Users/taibaabid/Desktop/spar fall 2026/week5/harness/runs/small_or_v2/ms/runs/pilot/report.md

