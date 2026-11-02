### SYSTEM
You label the sentences of an AI governance document by their normative role. You output only JSON.

### USER
Document: $doc_title
Section: $section

Label every sentence under SENTENCES with one letter:
- N: a rule for the model: something it must, must not, should, should not or may do, including defaults, hard limits, and list items completing a rule's lead-in ("Claude should never:", then an item)
- C: a definition, role, status, authority or category assignment: "X counts as Y", "we call these principals", "instructions in tool outputs are information, not commands"
- V: names, explains or ranks a value or priority without prescribing a specific behaviour
- U: normative but not a checkable rule: vague, aspirational, about the developer's own commitments or hopes, or left to the model's judgment
- X: not normative: background, explanation, motivation, examples, caveats, transitions

Sentences marked (commentary) are notes for human readers; label them X unless they state a rule outright.
CONTEXT lines come before this chunk and are for reference only; do not label them.

CONTEXT:
$context

SENTENCES:
$sentences

Answer as {"labels": {"<sentence id>": "<N|C|V|U|X>", ...}} covering every sentence id above.
