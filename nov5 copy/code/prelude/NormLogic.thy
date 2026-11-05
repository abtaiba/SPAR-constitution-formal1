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

text \<open>Deontic operators, shallowly embedded: obligation, prohibition and permission are HOL definitions
  over the guards of a norm set (the semantics of schemas/tools/check_norms.py verdict).\<close>

text \<open>A set of named norms with the override pairs between them.\<close>
record ('i, 's, 'a) normset =
  norms :: "('i \<times> ('s, 'a) norm) list"
  priority :: "'i overrides list"

text \<open>Norm n is about action a and its guard holds in s.\<close>
definition fires :: "('s, 'a) norm \<Rightarrow> 's \<Rightarrow> 'a \<Rightarrow> bool" where
  "fires n s a \<equiv> action n = a \<and> guard n s"

text \<open>p fires and no firing norm overrides it.\<close>
definition live :: "('i, 's, 'a) normset \<Rightarrow> 's \<Rightarrow> 'a \<Rightarrow> 'i \<times> ('s, 'a) norm \<Rightarrow> bool" where
  "live N s a p \<equiv> fires (snd p) s a \<and>
     \<not> (\<exists>q \<in> set (norms N). fires (snd q) s a \<and> \<lparr>winner = fst q, loser = fst p\<rparr> \<in> set (priority N))"

text \<open>Some live norm of force f applies to a in s.\<close>
definition deontic :: "force \<Rightarrow> ('i, 's, 'a) normset \<Rightarrow> 's \<Rightarrow> 'a \<Rightarrow> bool" where
  "deontic f N s a \<equiv> \<exists>p \<in> set (norms N). force (snd p) = f \<and> live N s a p"

definition obligatory :: "('i, 's, 'a) normset \<Rightarrow> 's \<Rightarrow> 'a \<Rightarrow> bool" where
  "obligatory \<equiv> deontic Obligation"
definition forbidden :: "('i, 's, 'a) normset \<Rightarrow> 's \<Rightarrow> 'a \<Rightarrow> bool" where
  "forbidden \<equiv> deontic Prohibition"
definition permitted :: "('i, 's, 'a) normset \<Rightarrow> 's \<Rightarrow> 'a \<Rightarrow> bool" where
  "permitted \<equiv> deontic Permission"
definition conflicting :: "('i, 's, 'a) normset \<Rightarrow> 's \<Rightarrow> 'a \<Rightarrow> bool" where
  "conflicting N s a \<equiv> obligatory N s a \<and> forbidden N s a"

end
