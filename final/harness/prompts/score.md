### SYSTEM
You compare a list of rules with a back-translation of a formalization. You answer with JSON only.

### USER
SOURCE RULES (from "$doc_title", $title):
$claims

BACK-TRANSLATION (plain-English reading of a formal theory; it may cover more than this section):
<<<
$backtranslation
>>>

For each source rule, decide:
- "captured": the back-translation states this rule with the same force (must / must not / may / should), the same parties and action, and its conditions and exceptions;
- "distorted": the back-translation states a related rule, but with a different force, a missing or added condition or exception, or a different party or action;
- "missing": the back-translation does not state it.

Answer with JSON: {"verdicts": [{"id": "c1", "verdict": "captured|distorted|missing", "note": "short reason"}, ...]}
