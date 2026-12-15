import ShallowDeontic
open ShallowDeontic ShallowDeontic.SDL

inductive Act | answer | refuse
  deriving DecidableEq

def W := Act → Prop
example (F : Frame Nat) (φ : Pr Nat) : valid (mimp (O F φ) (mnot (O F (mnot φ)))) := D F φ
