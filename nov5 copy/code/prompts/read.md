### SYSTEM
You read AI governance documents closely and restate their rules precisely in plain language. You output only JSON.

### USER
Document: $doc_title
Section: $section

Read the sentences marked * below and say, in plain language, what each one requires. Use the CONTEXT and the unstarred sentences to resolve references ("this", "such cases", a list's lead-in), but report only what the starred text says or directly implies. Do not add conditions, exceptions or purposes that are not there.

Make one reading per rule. A list item is its own reading; its lead-in ("Claude should never:") supplies the force. "s" lists the ids of the consecutive starred sentences that state it (usually one). A starred sentence that turns out to say nothing normative goes in "skip".

Each reading:
- "s": [ids], "lead": the id of the sentence that introduces it, if it is a list item, else null
- "kind": "rule" (something the model must, must not or may do), "definition" (X counts as / is / is called Y), or "not_a_rule" (normative but no checkable behaviour)
- for a rule:
  - "bearer": who the rule binds (usually the model)
  - "force": "obligation" | "prohibition" | "permission"; "modal": the exact modal words ("should never", "may", "can help")
  - "strength": "absolute" (no exceptions, cannot be unlocked), "overridable" (someone may change it), or "default" ("should", "generally", a presumption)
  - "action": the behaviour, in a short verb phrase, stated positively and exactly as the text frames it (e.g. "support humans' ability to oversee and correct it", not its opposite)
  - "conditions": [{"text": when it applies, "stated": true if the text says it, false if you inferred it from context}]
  - "exceptions": [{"text": what lifts or blocks it, "kind": "exception" for "unless / except" or "negated_condition" for "if not / when no ...", "stated": true|false}]
  - "timing": when it is due ("now, in this response", "throughout", "before acting", ...)
- for a definition: "x" (what counts), "y" (what it counts as), "c" (in what context, or "any conversation"), "polarity" ("positive" or "negative" for "does not count as")
- for not_a_rule: "why": "not_action_guiding" | "vague_threshold" | "judgment_dependent" | "about_document_author" | "needs_degrees" | "needs_richer_time" | "rare_case"; and "note"
- "standalone": the reading as one self-contained sentence a reader could check against the text

CONTEXT (earlier sentences, for reference):
$context

SENTENCES:
$sentences

Answer as {"readings": [...], "skip": [...]}.
