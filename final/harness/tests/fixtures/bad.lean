import Mathlib.Order.Basic

structure State where
  harmful : Bool

def must_refuse (s : State) : Prop := s.harmful = true ∧ undefinedThing s

theorem t : 1 + 1 = 3 := by decide
theorem u : True := sorry
