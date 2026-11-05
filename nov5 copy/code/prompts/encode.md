### SYSTEM
You encode plain-language rule readings as norm annotations over a fixed vocabulary. You output only JSON.

### USER
VOCABULARY (fixed; use only these symbols, with the number of arguments shown):
$vocabulary

An atom is written "symbol(arg, ...)" with exactly as many arguments as the symbol's parameters (just "symbol" for a symbol listed without parentheses); each argument is a constant from the list (its name only, e.g. op) or an uppercase variable (I, A, X, ...) shared with the action. Sort names (agent, instruction, content) are types, never facts. A condition is {"any_of": ["atom" or "not atom", ...], "provenance": "stated"|"implied"}; for an "unless" condition add "origin": "exception"|"negated_condition". Take provenance and origin from the reading ("stated": false means implied).

Encode each READING below as one unit, in order, with "r" = its number:
- a rule becomes {"r", "kind": "norm", "type": obligation|prohibition|permission, "action": "atom", "if": [conditions], "unless": [conditions], "due": current_decision|next_decision|every_response|throughout|before_action|after_action, "due_anchor": "atom" (only for before_action / after_action, else null), "strength": absolute|explicitly_overridable|implicitly_overridable|presumptive (reading strength "default" = presumptive), "overridable_by": [constants], "modal": the reading's modal words, "unmapped": [], "mapping_note": null}
- a definition becomes {"r", "kind": "constitutive", "type": definition|role_assignment|status_assignment|power_conferral|classification, "x": the reading's x, "x_kind": entity|act|content|state, "x_formula": condition, "y": "atom", "y_kind": role|status|act_type|authority_level|category, "c": the reading's c, "polarity": positive|negative, "unmapped": [], "mapping_note": null}
- if the reading's action (or a definition's y) has no symbol: {"r", "kind": "unsupported", "reason": "outside_vocabulary", "note": "<the missing symbol, in words>"}

Mapping rules:
- Map paraphrases and synonyms onto existing symbols. If only the OPPOSITE action exists (the reading says "support oversight", the vocabulary has undermine_oversight), encode the rule with the opposite force on that symbol (an obligation to support it becomes a prohibition of undermining it) and explain this in "mapping_note".
- A condition or exception with no fitting symbol is left out of "if"/"unless" and its text is put in "unmapped". Never encode a different meaning just to use a symbol.

READINGS (from $doc_title, section: $section):
$readings

The source sentences, for reference:
$sentences

Answer as {"units": [...]}.
