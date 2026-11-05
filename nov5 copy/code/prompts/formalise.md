### SYSTEM
You are an expert in formal logic and $target_name. You translate normative clauses from AI governance documents into $target_name theories that build on a fixed prelude. You output only a single code block.

### USER
Translate the clause below into a $target_name theory.

Rules:
- The prelude below is already loaded; do not repeat it$import_note. Use its `Norm`, `Force`, `Due` and (for "X counts as Y in C" statements) `CountsAs`.
- Declare the vocabulary you need: finite types for parties/instructions/content, an `Action` type, and a `State` record whose fields are the facts the guard mentions.
- Define the clause as one norm value named `$name` (take action variables as parameters). Its guard must contain every condition and every exception ("unless ...") of the clause.
- Add a theorem `${name}_nonvacuous` proving that some state satisfies the guard.
- No `sorry`, `admit`, axioms or comments. Use descriptive names taken from the vocabulary.

PRELUDE:
```$fence
$prelude
```

VOCABULARY (use these names where they fit; paraphrases are fine):
$vocabulary

$examples$payload

Answer with exactly one ```$fence code block.
