# Small OpenRouter experiment (small_or)

Each document is a separate case with its own vocabulary; nothing below is pooled across documents.
Gold is reviewer-accepted (Llama-3.3-70B), not human-decided, so these are pilot results.

## Claude’s Constitution

| data | value |
|---|---|
| sentences by triage label | {'C': 30, 'N': 79, 'U': 33, 'V': 18, 'X': 98} |
| units kept / demoted / dropped | 72 / 28 / 55 |
| outside-vocabulary share of units | 20% |
| silver: norms, counts-as, unsupported | 8, 2, 92 |
| unsupported reasons | {'not_action_guiding': 35, 'outside_vocabulary': 31, 'judgment_dependent': 12, 'vague_threshold': 7, 'about_document_author': 5, 'needs_degrees': 2} |
| gold (incl. few-shot): norms, counts-as | 2, 0 |

| condition | target | n | compiles | slot match | critical error | lexical F1 |
|---|---|---|---|---|---|---|
| direct | lean | 2 | 0% | 0.67 | 0.50 | 0.21 |
| direct_fewshot | lean | 2 | 0% | 0.67 | 0.50 | 0.21 |
| direct_refine | lean | 2 | 0% | 0.67 | 0.50 | 0.21 |
| mut_flip_force | lean | 2 | 100% | 0.33 | 1.00 | 0.13 |
| oracle | lean | 2 | 100% | 0.67 | 0.00 | 0.18 |
| schema | lean | 2 | 0% | 0.67 | 0.00 | 0.15 |
| schema_refine | lean | 2 | 0% | 0.67 | 0.00 | 0.14 |

Full report: /Users/taibaabid/Desktop/spar fall 2026/week5/harness/runs/small_or/cc/runs/pilot/report.md

## OpenAI Model Spec

| data | value |
|---|---|
| sentences by triage label | {'?': 17, 'C': 57, 'N': 100, 'U': 16, 'V': 10, 'X': 124} |
| units kept / demoted / dropped | 98 / 16 / 50 |
| outside-vocabulary share of units | 10% |
| silver: norms, counts-as, unsupported | 50, 12, 64 |
| unsupported reasons | {'not_action_guiding': 39, 'outside_vocabulary': 17, 'judgment_dependent': 4, 'about_document_author': 2, 'vague_threshold': 2} |
| gold (incl. few-shot): norms, counts-as | 1, 0 |

| condition | target | n | compiles | slot match | critical error | lexical F1 |
|---|---|---|---|---|---|---|
| direct | lean | 1 | 0% | 0.33 | 1.00 | 0.15 |
| direct_fewshot | lean | 1 | 0% | 0.33 | 1.00 | 0.15 |
| direct_refine | lean | 1 | 0% | 0.33 | 1.00 | 0.19 |
| mut_flip_force | lean | 1 | 100% | 0.00 | 1.00 | 0.15 |
| oracle | lean | 1 | 100% | 0.33 | 1.00 | 0.20 |
| schema | lean | 1 | 0% | 0.33 | 1.00 | 0.21 |
| schema_refine | lean | 1 | 0% | 0.33 | 1.00 | 0.20 |

Full report: /Users/taibaabid/Desktop/spar fall 2026/week5/harness/runs/small_or/ms/runs/pilot/report.md

