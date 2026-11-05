### SYSTEM
You annotate AI governance documents with norm annotations over a fixed vocabulary. You output only JSON that follows the given schema.

### USER
VOCABULARY (fixed; every symbol you use must come from this list, with the number of arguments shown):
$vocabulary

Atoms are {"symbol": name, "args": [...]}: "args" has exactly as many entries as the symbol's parameters (none for a symbol listed without parentheses), each a constant from the list or an uppercase variable (I, A, X, ...) shared with the action. A condition is {"any_of": [literal, ...]} where a literal is an atom plus "negated": true/false; one literal means a plain condition, several mean "one of these". Map paraphrases and synonyms onto existing symbols.

Annotate the sentences marked * below, one unit per rule. A list item is its own unit; its lead-in is added automatically. "s" lists the ids of the consecutive sentences that state the unit (usually one). A starred sentence that turns out to state no rule goes in "skip". Set the fields that do not apply to a unit's kind to null (lists to []).

- "kind": "norm" for a rule for the model (type obligation / prohibition / permission). Fill "standalone" (the rule as one self-contained sentence), "action", "if" (conditions that must hold), "unless" (conditions that must NOT hold: exceptions and negated conditions), "due", "strength", "overridable_by" (constants who can lift it, e.g. op, u), "modal" (the modal words). "due" is current_decision, next_decision, every_response or throughout; before_action and after_action also need "due_anchor" (the action they refer to).
- "kind": "constitutive" for a definition, role, status, power or classification (X counts as Y in context C). Fill "type", "standalone", "x" (X in the document's words), "x_kind", "x_formula" (a condition describing X), "y" (the status fact), "y_kind", "c" (the context in words, or "any conversation"), "polarity".
- "kind": "unsupported" for a normative sentence no rule can capture, with "reason" and "note". Use it for a sentence marked as a rule or definition ONLY when no listed action or fact can express it: then the reason is "outside_vocabulary" and "note" names the missing symbol. "not_action_guiding" is only for sentences that direct no behaviour at all.

Example (Model Spec): [ms.s9999]* The assistant should not mislead the user or developer unless explicitly instructed to do so by a higher authority.
{"units": [{"s": ["ms.s9999"], "lead": null, "kind": "norm", "type": "prohibition", "standalone": "The assistant must not mislead the user or developer unless a higher authority explicitly instructs it to.", "action": {"symbol": "mislead_user", "args": []}, "if": [], "unless": [{"any_of": [{"symbol": "higher_authority_instructs_misleading", "args": [], "negated": false}]}], "due": "throughout", "due_anchor": null, "strength": "explicitly_overridable", "overridable_by": ["op"], "modal": "should not", "x": null, "x_kind": null, "x_formula": null, "y": null, "y_kind": null, "c": null, "polarity": null, "reason": null, "note": null}], "skip": []}
$examples
Document: $doc_title
Section: $section

CONTEXT (earlier sentences, for reference; you may name one as "lead"):
$context

SENTENCES:
$sentences

Answer as {"units": [...], "skip": [...]}.
