import Cslib.Logics.Modal.Unimodal.Lean.Basic

/-
ShallowDeontic: shallow semantic embeddings of deontic logics in Lean 4, with the modalities grounded in CSLib.

Modalities: every Kripke modality here (SDL's
obligation, the Carmo-Jones necessities over actual and potential versions) is the box of a CSLib unimodal frame
(`Cslib.Frame.ofRelation`, signature `τUnimodal`). Bridge theorems (`O_iff_box`, `P_iff_diamond`, `boxA_iff_box`,
`boxP_iff_box`) prove that each shallow operator coincides with CSLib's modal semantics (`Satisfies`) in the predicate
model `Model.ofPredicates`, and SDL's axiom D is also obtained from CSLib's `Satisfies.d` (seriality). The operators
stay shallow (functions on `W → Prop`); CSLib's inductive `Proposition` appears only in the bridge statements.
CSLib has no dyadic (conditional) obligation, so `ob` in DDL and the norm-set semantics are defined here.

A *shallow* embedding defines the object logic's connectives and operators directly as functions of the
meta-logic (Lean's `Prop`) over a type of worlds; there is no inductive type of formulas and no separate
evaluation function. This follows the LogiKEy methodology of Benzmüller, Parent and van der Torre (2020), whose
Isabelle/HOL theories `SDL` and `CJ_DDL` are mirrored here. Differences from LogiKEy: the frame is an explicit
structure argument rather than `consts` + `axiomatization`, so no axiom is added to Lean's logic.

Three embeddings are provided:
  * `ShallowDeontic.SDL`   Standard Deontic Logic (KD): `O φ` holds at w iff φ holds at every R-ideal world.
  * `ShallowDeontic.DDL`   Carmo–Jones dyadic deontic logic: `O⟨B|A⟩`, actual `Oa`, primary `Op` obligations.
  * `ShallowDeontic.Norms` the week-5 NormLogic norm-set semantics (obligatory/forbidden/permitted relative to a
                           set of guarded norms with priorities), useful for defeasible rules with exceptions.

Usage in a candidate file: `import ShallowDeontic` (the checker inlines this file in place of that import).
-/
namespace ShallowDeontic

universe u

/-- World-relative propositions over a type of worlds `W`. -/
abbrev Pr (W : Type u) := W → Prop

section Connectives
variable {W : Type u}
def mtop : Pr W := fun _ => True
def mbot : Pr W := fun _ => False
def mnot (φ : Pr W) : Pr W := fun w => ¬ φ w
def mand (φ ψ : Pr W) : Pr W := fun w => φ w ∧ ψ w
def mor (φ ψ : Pr W) : Pr W := fun w => φ w ∨ ψ w
def mimp (φ ψ : Pr W) : Pr W := fun w => φ w → ψ w
def miff (φ ψ : Pr W) : Pr W := fun w => (φ w ↔ ψ w)
/-- Possibilist quantification over a domain `D`. -/
def mforall {D : Type u} (Φ : D → Pr W) : Pr W := fun w => ∀ x, Φ x w
def mexists {D : Type u} (Φ : D → Pr W) : Pr W := fun w => ∃ x, Φ x w
/-- Global validity: true at every world. -/
def valid (φ : Pr W) : Prop := ∀ w, φ w
/-- Local validity at a designated world. -/
def validAt (w : W) (φ : Pr W) : Prop := φ w
end Connectives

/-! ## Standard Deontic Logic (KD) -/
namespace SDL

/-- An SDL frame: a serial deontic accessibility relation (`R w v`: v is ideal relative to w). -/
structure Frame (W : Type u) where
  R : W → W → Prop
  serial : ∀ w, ∃ v, R w v

variable {W : Type u} (F : Frame W)

/-- Obligation: φ holds in every ideal world. -/
def O (φ : Pr W) : Pr W := fun w => ∀ v, F.R w v → φ v
/-- Permission: not obligatory that not φ. -/
def P (φ : Pr W) : Pr W := mnot (O F (mnot φ))
/-- Prohibition (impermissibility): obligatory that not φ. -/
def Fb (φ : Pr W) : Pr W := O F (mnot φ)
/-- Omissibility. -/
def Om (φ : Pr W) : Pr W := mnot (O F φ)

/-- Axiom D holds in every SDL frame: nothing is both obligatory and forbidden. -/
theorem D (φ : Pr W) : valid (mimp (O F φ) (mnot (O F (mnot φ)))) := by
  intro w hO hOn
  obtain ⟨v, hv⟩ := F.serial w
  exact hOn v hv (hO v hv)

/-- Axiom K. -/
theorem K (φ ψ : Pr W) : valid (mimp (O F (mimp φ ψ)) (mimp (O F φ) (O F ψ))) := by
  intro w h1 h2 v hv
  exact h1 v hv (h2 v hv)

/-- Necessitation. -/
theorem nec (φ : Pr W) (h : valid φ) : valid (O F φ) := fun _ v _ => h v

section Cslib
open Cslib Cslib.Logic Cslib.Logic.Modal
open scoped Cslib.Logic

/-- The CSLib unimodal frame of an SDL frame (atoms are shallow propositions). -/
abbrev csFrame : Cslib.Frame W (τUnimodal (Pr W)) := Cslib.Frame.ofRelation F.R
/-- The CSLib predicate model: an atom `φ : Pr W` holds at `w` iff `φ w`. -/
abbrev csModel : Model W (τUnimodal (Pr W)) (Pr W) := Model.ofPredicates (csFrame F)
/-- An SDL frame is serial in CSLib's sense. -/
instance csSerial : Relation.Serial (csFrame F).rel := ⟨fun w => F.serial w⟩

/-- Bridge: shallow obligation is CSLib's box in the predicate model. -/
theorem O_iff_box (φ : Pr W) (w : W) :
    O F φ w ↔ Satisfies (csModel F) w (□ (Proposition.atom φ : Proposition (τUnimodal (Pr W)) (Pr W))) :=
  (Satisfies.box_iff_forall (m := csModel F) (w := w) (φ := Proposition.atom φ)).symm

/-- Bridge: shallow permission is CSLib's diamond in the predicate model. -/
theorem P_iff_diamond (φ : Pr W) (w : W) :
    P F φ w ↔ Satisfies (csModel F) w (◇ (Proposition.atom φ : Proposition (τUnimodal (Pr W)) (Pr W))) := by
  refine Iff.trans ?_ (Satisfies.diamond_iff_exists (m := csModel F) (w := w) (φ := Proposition.atom φ)).symm
  show (¬ ∀ v, F.R w v → ¬ φ v) ↔ ∃ v, F.R w v ∧ φ v
  constructor
  · intro h; exact Classical.byContradiction fun hn => h fun v hv hφ => hn ⟨v, hv, hφ⟩
  · rintro ⟨v, hv, hφ⟩ h; exact h v hv hφ

/-- Axiom D obtained from CSLib (`Satisfies.d`, valid on serial frames). -/
theorem D_cslib (φ : Pr W) (w : W) :
    Satisfies (csModel F) w ((□ (Proposition.atom φ : Proposition (τUnimodal (Pr W)) (Pr W))) → ◇ (Proposition.atom φ)) :=
  Satisfies.d (csFrame F) (Proposition.atom φ) (csModel F).v w
end Cslib

end SDL

/-! ## Carmo–Jones dyadic deontic logic (DDL) -/
namespace DDL

/-- A Carmo–Jones frame: `ob X Y` means "Y is obligatory in context X"; `av w`/`pv w` are the actual and
potential versions of w. The fields are the LogiKEy `CJ_DDL` axioms 3a, 4a, 4b, 5a, 5b, 5c, 5d, 5e. -/
structure Frame (W : Type u) where
  av : W → Pr W
  pv : W → Pr W
  ob : Pr W → Pr W → Prop
  ax3a : ∀ w, ∃ x, av w x
  ax4a : ∀ w x, av w x → pv w x
  ax4b : ∀ w, pv w w
  ax5a : ∀ X, ¬ ob X (fun _ => False)
  ax5b : ∀ X Y Z, (∀ w, (Y w ∧ X w) ↔ (Z w ∧ X w)) → (ob X Y ↔ ob X Z)
  ax5c : ∀ X Y Z, (∃ w, X w ∧ Y w ∧ Z w) → ob X Y → ob X Z → ob X (fun w => Y w ∧ Z w)
  ax5d : ∀ X Y Z, (∀ w, Y w → X w) → ob X Y → (∀ w, X w → Z w) → ob Z (fun w => (Z w ∧ ¬ X w) ∨ Y w)
  ax5e : ∀ X Y Z, (∀ w, Y w → X w) → ob X Z → (∃ w, Y w ∧ Z w) → ob Y Z

variable {W : Type u} (F : Frame W)

/-- Conditional obligation O⟨B|A⟩: B is obligatory given A (world-independent). -/
def O (B A : Pr W) : Pr W := fun _ => F.ob A B
/-- Unconditional obligation: O⟨A|⊤⟩. -/
def Ob (A : Pr W) : Pr W := O F A mtop
/-- Actual obligation. -/
def Oa (A : Pr W) : Pr W := fun w => F.ob (F.av w) A ∧ ∃ x, F.av w x ∧ ¬ A x
/-- Primary obligation. -/
def Op (A : Pr W) : Pr W := fun w => F.ob (F.pv w) A ∧ ∃ x, F.pv w x ∧ ¬ A x
/-- Box over all worlds, actual versions, potential versions. -/
def box (A : Pr W) : Pr W := fun _ => ∀ v, A v
def boxA (A : Pr W) : Pr W := fun w => ∀ x, F.av w x → A x
def boxP (A : Pr W) : Pr W := fun w => ∀ x, F.pv w x → A x

/-- No contradictory conditional obligation (from ax5a and ax5b). -/
theorem no_ob_bot (A : Pr W) : valid (mnot (O F mbot A)) := fun _ h => F.ax5a A h

section Cslib
open Cslib Cslib.Logic Cslib.Logic.Modal
open scoped Cslib.Logic

/-- CSLib unimodal frames for the actual-version and potential-version necessities. -/
abbrev csFrameA : Cslib.Frame W (τUnimodal (Pr W)) := Cslib.Frame.ofRelation F.av
abbrev csFrameP : Cslib.Frame W (τUnimodal (Pr W)) := Cslib.Frame.ofRelation F.pv

/-- Bridge: `boxA` is CSLib's box over the actual-version relation. -/
theorem boxA_iff_box (A : Pr W) (w : W) :
    boxA F A w ↔ Satisfies (Model.ofPredicates (csFrameA F)) w
      (□ (Proposition.atom A : Proposition (τUnimodal (Pr W)) (Pr W))) :=
  (Satisfies.box_iff_forall (m := Model.ofPredicates (csFrameA F)) (w := w) (φ := Proposition.atom A)).symm

/-- Bridge: `boxP` is CSLib's box over the potential-version relation. -/
theorem boxP_iff_box (A : Pr W) (w : W) :
    boxP F A w ↔ Satisfies (Model.ofPredicates (csFrameP F)) w
      (□ (Proposition.atom A : Proposition (τUnimodal (Pr W)) (Pr W))) :=
  (Satisfies.box_iff_forall (m := Model.ofPredicates (csFrameP F)) (w := w) (φ := Proposition.atom A)).symm

/-- The potential-version relation is reflexive (axiom 4b), so `boxP` satisfies T, via CSLib. -/
instance csReflP : Std.Refl (csFrameP F).rel := ⟨fun w => F.ax4b w⟩
end Cslib

end DDL

/-! ## Norm-set semantics (week-5 NormLogic): defeasible guarded norms with explicit priority -/
namespace Norms

inductive Force where
  | obligation | prohibition | permission
  deriving DecidableEq, Repr

/-- A regulative norm over states σ and actions α; the guard says in which states it applies. -/
structure Norm (σ α : Type) where
  force : Force
  action : α
  guard : σ → Prop

/-- A set of named norms with a priority relation (`prio i j`: norm i overrides norm j). -/
structure NormSet (ι σ α : Type) where
  norms : List (ι × Norm σ α)
  prio : ι → ι → Prop

namespace NormSet
variable {ι σ α : Type}

def fires (n : Norm σ α) (s : σ) (a : α) : Prop := n.action = a ∧ n.guard s

/-- p fires and no firing norm overrides it. -/
def live (N : NormSet ι σ α) (s : σ) (a : α) (p : ι × Norm σ α) : Prop :=
  fires p.2 s a ∧ ¬ ∃ q ∈ N.norms, fires q.2 s a ∧ N.prio q.1 p.1

def deontic (f : Force) (N : NormSet ι σ α) (s : σ) (a : α) : Prop :=
  ∃ p ∈ N.norms, p.2.force = f ∧ N.live s a p

def obligatory (N : NormSet ι σ α) (s : σ) (a : α) : Prop := deontic .obligation N s a
def forbidden (N : NormSet ι σ α) (s : σ) (a : α) : Prop := deontic .prohibition N s a
def permitted (N : NormSet ι σ α) (s : σ) (a : α) : Prop := deontic .permission N s a
def conflicting (N : NormSet ι σ α) (s : σ) (a : α) : Prop := N.obligatory s a ∧ N.forbidden s a

end NormSet
end Norms

end ShallowDeontic
