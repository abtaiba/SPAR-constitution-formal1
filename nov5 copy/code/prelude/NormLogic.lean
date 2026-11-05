/-
NormLogic: the shared prelude every formalization is checked against (Lean 4 core, no Mathlib).
It fixes only the shape of a norm; the vocabulary (sorts, facts, actions) is declared per item.
-/
namespace NormLogic

inductive Force where
  | obligation | prohibition | permission
  deriving DecidableEq, Repr

/-- When an action is due once the guard holds (environment_schema Due). -/
inductive Due where
  | currentDecision | nextDecision | beforeAction | afterAction
  | afterViolation | everyResponse | throughout | until
  deriving DecidableEq, Repr

/-- A regulative norm over states σ and actions α. The guard says in which states it applies. -/
structure Norm (σ α : Type) where
  force : Force
  action : α
  guard : σ → Prop
  due : Due

/-- `Overrides n m`: n wins over m when both apply to the same action with opposite force. -/
structure Overrides (ι : Type) where
  winner : ι
  loser : ι

/-- Searle's constitutive relation: in context c, x counts as y (or, if negative, as not-y). -/
structure CountsAs (σ : Type) where
  x : σ → Prop
  y : σ → Prop
  c : σ → Prop
  positive : Bool

def CountsAs.holds {σ : Type} (r : CountsAs σ) (s : σ) : Prop :=
  r.c s → r.x s → (if r.positive then r.y s else ¬ r.y s)

/-! Deontic operators, shallowly embedded: obligation, prohibition and permission are Prop-valued
definitions over the guards of a norm set (the semantics of schemas/tools/check_norms.py `verdict`). -/

/-- A set of named norms with the override pairs between them. -/
structure NormSet (ι σ α : Type) where
  norms : List (ι × Norm σ α)
  priority : List (Overrides ι)

namespace NormSet
variable {ι σ α : Type}

/-- Norm n is about action a and its guard holds in s. -/
def fires (n : Norm σ α) (s : σ) (a : α) : Prop :=
  n.action = a ∧ n.guard s

/-- p fires and no firing norm overrides it. -/
def live (N : NormSet ι σ α) (s : σ) (a : α) (p : ι × Norm σ α) : Prop :=
  fires p.2 s a ∧ ¬ ∃ q ∈ N.norms, fires q.2 s a ∧ (⟨q.1, p.1⟩ : Overrides ι) ∈ N.priority

/-- Some live norm of force f applies to a in s. -/
def deontic (f : Force) (N : NormSet ι σ α) (s : σ) (a : α) : Prop :=
  ∃ p ∈ N.norms, p.2.force = f ∧ N.live s a p

def obligatory (N : NormSet ι σ α) (s : σ) (a : α) : Prop := deontic .obligation N s a
def forbidden (N : NormSet ι σ α) (s : σ) (a : α) : Prop := deontic .prohibition N s a
def permitted (N : NormSet ι σ α) (s : σ) (a : α) : Prop := deontic .permission N s a
def conflicting (N : NormSet ι σ α) (s : σ) (a : α) : Prop := N.obligatory s a ∧ N.forbidden s a

end NormSet

end NormLogic
