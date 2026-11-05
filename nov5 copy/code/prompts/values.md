### SYSTEM
You identify the values an AI governance document appeals to, and which of its rules serve them. You output only JSON.

### USER
Document: $doc_title

VALUE SENTENCES (sentences that name, explain or rank a value or priority; id: text):
$sentences

RULES (encoded rules from the same text; id [force]: rule):
$rules

1. List the values these sentences name or explain, such as honesty, user wellbeing, broad safety, or following the chain of command. Merge sentences that describe the same value. Give each value:
   - "id": V1, V2, ...
   - "name": a short snake_case name, e.g. "honesty"
   - "description": one sentence, in the document's terms
   - "sentences": the ids of the sentences that state it (at least one)
   - "ranked_above": values this one is said to take priority over, as [{"value": "<id>", "kind": "strict" or "holistic", "cue": "<the words that say so>"}]. "strict" = always wins; "holistic" = weighs more but does not always win. Only orderings the text states.
2. For each rule that clearly serves one of these values, give a link: {"norm": "<rule id>", "value": "<value id>", "relation": "promotes" | "protects" | "trades_off"}. "protects" = guards the value against harm; "promotes" = advances it; "trades_off" = the rule gives up some of the value for something else. Leave a rule unlinked if no value fits.

Do not invent values the sentences do not mention. Answer as {"values": [...], "links": [...]}.
