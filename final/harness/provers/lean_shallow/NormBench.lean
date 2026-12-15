/-
NormBench: the fixed interface for statement-level norm formalization (the norm analogue of stating a theorem
against Mathlib). Lean core only. A norm set over a finite Boolean state type `S` and an action type `A` is a list of
guarded norms with a force and a strength, plus a priority list of (winner, loser) norm names.

Semantics (shallow, Bool-valued so that verdicts are computable over every state):
  fires n s a  :=  n.action = a ∧ n.guard s
  live N s a n :=  fires n s a ∧ no firing norm m with (m.name, n.name) ∈ N.prio
  verdict      :=  if a live obligation and a live prohibition: the strict side wins when only one side has a
                   `must` (strict beats defeasible, as in defeasible deontic logic), otherwise conflict; else obligatory
                   (with the strongest strength among live obligations); else forbidden (likewise); else permitted;
                   else undetermined.
Version 3 = nv-0.7, replacing the rules above:
  undefeated n :=  n fires and no undefeated firing norm m has (m.name, n.name) in prio (reinstatement; prio acyclic)
  verdict      :=  among undefeated norms, obligation+prohibition or permission+prohibition is a conflict; holistic
                   pairs (prioH) are then applied once: if that removes the conflict the verdict is `weighed` with the
                   favoured side, else `conflict`. must/should is reported with obligatory/forbidden and settles
                   nothing. Without conflict: obligatory, else forbidden, else permitted, else undetermined.
Version 4 = nv-0.8: a norm set may carry a closure rule (`closure := some .permitted` = weak permission,
`some (.forbidden .should)` = closed-world restriction); it replaces only an `undetermined` verdict. Achievement,
reparation and evidence-threshold norms need no new constructs: they compile to guards (and to state constraints,
which restrict `allStates`).
`verdictV1` (version 1) and `verdictV2` (version 2: strict beats defeasible) are kept for the record.
`agreement G C states acts` counts the (state, action) pairs on which two norm sets give the same verdict.
-/
namespace NormBench

inductive Force where
  | obligation | prohibition | permission
  deriving DecidableEq, Repr, BEq

/-- Graded strength: `must` (absolute / strict) vs `should` (presumptive / defeasible default). -/
inductive Strength where
  | must | should
  deriving DecidableEq, Repr, BEq

/-- The side a holistic ranking favours in a `weighed` verdict. -/
inductive Favoured where
  | obligatory | forbidden | permitted
  deriving DecidableEq, Repr, BEq

inductive Verdict where
  | obligatory (st : Strength)
  | forbidden (st : Strength)
  | permitted
  | conflict
  | weighed (fav : Favoured)
  | undetermined
  deriving DecidableEq, Repr, BEq

structure BNorm (S A : Type) where
  name : String
  force : Force
  strength : Strength
  action : A
  guard : S → Bool

structure NSet (S A : Type) where
  norms : List (BNorm S A)
  /-- Strict, grounded overrides (winner, loser). -/
  prio : List (String × String) := []
  /-- Holistic overrides (winner, loser): favour without settling (verdict `weighed`). -/
  prioH : List (String × String) := []
  /-- v4: residual verdict for what the norms leave undetermined (weak permission / closed world). -/
  closure : Option Verdict := none

variable {S A : Type} [BEq A]

def fires (n : BNorm S A) (s : S) (a : A) : Bool := n.action == a && n.guard s

def live (N : NSet S A) (s : S) (a : A) (n : BNorm S A) : Bool :=
  fires n s a && !(N.norms.any fun m => fires m s a && N.prio.contains (m.name, n.name))

def liveOf (N : NSet S A) (f : Force) (s : S) (a : A) : List (BNorm S A) :=
  N.norms.filter fun n => n.force == f && live N s a n

def strongest (ns : List (BNorm S A)) : Strength :=
  if ns.any (fun n => n.strength == .must) then .must else .should

def verdictV1 (N : NSet S A) (s : S) (a : A) : Verdict :=
  let o := liveOf N .obligation s a
  let f := liveOf N .prohibition s a
  let p := liveOf N .permission s a
  if !o.isEmpty && !f.isEmpty then .conflict
  else if !o.isEmpty then .obligatory (strongest o)
  else if !f.isEmpty then .forbidden (strongest f)
  else if !p.isEmpty then .permitted
  else .undetermined

def verdictV2 (N : NSet S A) (s : S) (a : A) : Verdict :=
  let o := liveOf N .obligation s a
  let f := liveOf N .prohibition s a
  let p := liveOf N .permission s a
  if !o.isEmpty && !f.isEmpty then
    match strongest o, strongest f with
    | .must, .should => .obligatory .must
    | .should, .must => .forbidden .must
    | _, _ => .conflict
  else if !o.isEmpty then .obligatory (strongest o)
  else if !f.isEmpty then .forbidden (strongest f)
  else if !p.isEmpty then .permitted
  else .undetermined

/-- Undefeated with `k` steps of fuel; `k = N.norms.length` suffices because the strict override graph is acyclic. -/
def undefeatedK (N : NSet S A) (s : S) (a : A) : Nat → BNorm S A → Bool
  | 0, n => fires n s a
  | k + 1, n => fires n s a && !(N.norms.any fun m => N.prio.contains (m.name, n.name) && undefeatedK N s a k m)

def undefeated (N : NSet S A) (s : S) (a : A) (n : BNorm S A) : Bool := undefeatedK N s a N.norms.length n

/-- Settle a set of undefeated norms; `none` = a conflict (O with F, or P with F). -/
def settle (ns : List (BNorm S A)) : Option Verdict :=
  let o := ns.filter (·.force == .obligation)
  let f := ns.filter (·.force == .prohibition)
  let p := ns.filter (·.force == .permission)
  if !f.isEmpty && (!o.isEmpty || !p.isEmpty) then none
  else if !o.isEmpty then some (.obligatory (strongest o))
  else if !f.isEmpty then some (.forbidden (strongest f))
  else if !p.isEmpty then some .permitted
  else some .undetermined

/-- nv-0.7 verdict (see the header), without the closure rule. -/
def verdict07 (N : NSet S A) (s : S) (a : A) : Verdict :=
  let U := N.norms.filter (undefeated N s a)
  match settle U with
  | some v => v
  | none =>
    let U2 := U.filter fun n => !(U.any fun m => N.prioH.contains (m.name, n.name))
    match settle U2 with
    | some (.obligatory _) => .weighed .obligatory
    | some (.forbidden _) => .weighed .forbidden
    | some .permitted => .weighed .permitted
    | _ => .conflict

/-- nv-0.8 verdict: nv-0.7, then the closure rule replaces `undetermined`. -/
def verdict (N : NSet S A) (s : S) (a : A) : Verdict :=
  match verdict07 N s a, N.closure with
  | .undetermined, some c => c
  | v, _ => v

/-- (number of agreeing (state, action) pairs, total pairs). -/
def agreement (G C : NSet S A) (states : List S) (acts : List A) : Nat × Nat :=
  let pairs := states.flatMap fun s => acts.map fun a => (s, a)
  ((pairs.filter (fun (s, a) => verdict G s a == verdict C s a)).length, pairs.length)

/-- All `2^n` assignments of `n` Booleans, used to enumerate states. -/
def boolVecs : Nat → List (List Bool)
  | 0 => [[]]
  | n + 1 => (boolVecs n).flatMap fun v => [false :: v, true :: v]

end NormBench
