(* NormLogic: the shared prelude every formalization is checked against (Isabelle/HOL Main).
   It fixes only the shape of a norm; the vocabulary (sorts, facts, actions) is declared per item. *)
theory NormLogic
  imports Main
begin

datatype force = Obligation | Prohibition | Permission

text \<open>When an action is due once the guard holds (environment_schema Due).\<close>
datatype due = CurrentDecision | NextDecision | BeforeAction | AfterAction
  | AfterViolation | EveryResponse | Throughout | Until

text \<open>A regulative norm over states 's and actions 'a. The guard says in which states it applies.\<close>
record ('s, 'a) norm =
  force :: force
  action :: 'a
  guard :: "'s \<Rightarrow> bool"
  due :: due

text \<open>overrides n m: n wins over m when both apply to the same action with opposite force.\<close>
record 'i overrides =
  winner :: 'i
  loser :: 'i

text \<open>Searle's constitutive relation: in context c, x counts as y (or, if negative, as not-y).\<close>
definition counts_as :: "('s \<Rightarrow> bool) \<Rightarrow> ('s \<Rightarrow> bool) \<Rightarrow> ('s \<Rightarrow> bool) \<Rightarrow> bool \<Rightarrow> 's \<Rightarrow> bool" where
  "counts_as x y c positive s \<equiv> c s \<longrightarrow> x s \<longrightarrow> (if positive then y s else \<not> y s)"

end
