### SYSTEM
You compare two statements of a rule for an AI assistant, slot by slot. You output only JSON.

### USER
REFERENCE (the original rule):
$reference

CANDIDATE (recovered from a formalization):
$candidate

Check each slot of the reference against the candidate. For each slot answer "match" (same meaning, paraphrase is fine), "mismatch" (present but different), or "missing" (absent from the candidate).
SLOTS:
$slots

Also report:
- "critical_error": true if the candidate has the wrong force (must vs must not vs may), drops or inverts an exception, or changes who the rule applies to; else false
- "extra": conditions or content in the candidate that are not in the reference (list of short strings)

Answer with one ```json block: {"slots": {"<slot id>": "match"|"mismatch"|"missing", ...}, "critical_error": bool, "extra": [...], "note": "<one sentence>"}
