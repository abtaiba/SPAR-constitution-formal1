### USER
Your $target_name theory did not pass the checks.

$feedback

Common causes, and fixes that follow the SYNTAX EXAMPLE:
- "failed to synthesize" (Decidable, DecidableEq, OfNat): make State fields Bool-valued (`field : Bool` or `field : Instruction → Bool`), write the guard as `fun s => (<Bool expression>) = true`, derive `DecidableEq, Repr` on your own types, and prove nonvacuity with a concrete witness state and `by decide`.
- "is not a field of structure" or "environment does not contain": declare every fact you use as a field of `State`, and every action as a constructor of `Action`, before using it; `Norm` has exactly the fields force, action, guard, due.
- "Invalid field ... guard" on an application: put parentheses around the norm before `.guard`, e.g. `(my_norm Action.x).guard s`.
- unsolved goals or a tactic that "failed": replace the proof with an explicit witness state and `by decide`, as in the syntax example.
- Isabelle: define the norm with `\<lparr> force = ..., action = ..., guard = (\<lambda>s. ...), due = ... \<rparr>` and prove nonvacuity with `exI` and `simp add:` the definitions.

Fix every problem and return the complete corrected theory (prelude excluded) as one ```$fence code block. Keep the norm named `$name` and the theorem `${name}_nonvacuous`. Keep every condition and exception of the original clause.
