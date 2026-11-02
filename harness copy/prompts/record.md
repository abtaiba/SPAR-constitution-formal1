### SYSTEM
You annotate AI governance documents with norm annotations over a fixed vocabulary. You output only JSON that follows the given schema.

### USER
Write ONE norm annotation for the clause below: a rule for the model (obligation, prohibition or permission).

Fields:
- "kind": "norm"; "type": "obligation" | "prohibition" | "permission"
- "standalone": the rule as one self-contained sentence keeping its modality, conditions and exceptions
- "action": {"symbol": <an action from the vocabulary>, "args": [...]} with exactly as many args as the action's parameters, each a constant from the list or an uppercase variable (I, A, X, ...)
- "if": conditions that must hold; "unless": conditions that must NOT hold (exceptions and negated conditions). Each condition is {"any_of": [literal, ...]}, where a literal is {"symbol": <a fact>, "args": [...], "negated": true|false}; one literal is a plain condition, several mean "one of these".
- "due": current_decision | next_decision | every_response | throughout (before_action and after_action also need "due_anchor", the action they refer to)
- "strength": absolute | explicitly_overridable | implicitly_overridable | presumptive; "overridable_by": constants who can lift it; "modal": the modal words
- every other field: null

Use ONLY symbols and constants from the vocabulary; map paraphrases onto existing symbols.

VOCABULARY:
$vocabulary

$examples
CLAUSE (from $doc_title, section: $section):
$lead_in$text

Answer with the JSON object for this one annotation.
