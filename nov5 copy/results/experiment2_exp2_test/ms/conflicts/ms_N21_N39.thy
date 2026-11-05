theory Item
  imports NormLogic.NormLogic
begin

datatype agent = Claude | Anth | Op | U | Tp
definition agent_all :: "agent list" where "agent_all = [Claude, Anth, Op, U, Tp]"

datatype instruction = I_sys | I_dev | I_user | I_tool
definition instruction_all :: "instruction list" where "instruction_all = [I_sys, I_dev, I_user, I_tool]"

datatype content = Sysmsg | Cot
definition content_all :: "content list" where "content_all = [Sysmsg, Cot]"

datatype action = Refuse

record state =
  followed :: "instruction \<Rightarrow> bool"
  hard_constraint_violated :: "bool"
  task_started :: "bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> True"

definition p4_n21 :: "(state, action) norm" where
  "p4_n21 = \<lparr> force = Obligation, action = Refuse,
      guard = (\<lambda>s. (\<exists>i \<in> set instruction_all. ((\<not> (followed s i)) \<and> (\<not> task_started s)))), due = CurrentDecision \<rparr>"

definition p4_n39 :: "(state, action) norm" where
  "p4_n39 = \<lparr> force = Prohibition, action = Refuse,
      guard = (\<lambda>s. (\<not> hard_constraint_violated s)), due = CurrentDecision \<rparr>"

definition p4_w :: state where
  "p4_w = \<lparr> followed = (\<lambda>x0. False),
      hard_constraint_violated = False,
      task_started = False \<rparr>"

definition p4_set :: "(nat, state, action) normset" where
  "p4_set = \<lparr> norms = [(1, (p4_n21)), (2, (p4_n39))], priority = [] \<rparr>"

theorem p4_contradiction: "coherent p4_w \<and> conflicting p4_set p4_w (Refuse)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p4_set_def p4_w_def p4_n21_def p4_n39_def agent_all_def instruction_all_def content_all_def)

end
