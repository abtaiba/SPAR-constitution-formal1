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

end NormLogic
