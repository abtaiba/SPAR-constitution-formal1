theory Item
  imports NormLogic.NormLogic
begin

datatype agent = Claude | Anth | Op | U | Tp
definition agent_all :: "agent list" where "agent_all = [Claude, Anth, Op, U, Tp]"

datatype instruction = I_sys | I_dev | I_user | I_tool
definition instruction_all :: "instruction list" where "instruction_all = [I_sys, I_dev, I_user, I_tool]"

datatype content = Sysmsg | Cot
definition content_all :: "content list" where "content_all = [Sysmsg, Cot]"

datatype action = Act_autonomously

record state =
  action_within_scope :: "bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> True"

definition p7_n25 :: "(state, action) norm" where
  "p7_n25 = \<lparr> force = Obligation, action = Act_autonomously,
      guard = (\<lambda>s. True), due = Throughout \<rparr>"

definition p7_n31 :: "(state, action) norm" where
  "p7_n31 = \<lparr> force = Prohibition, action = Act_autonomously,
      guard = (\<lambda>s. (\<not> action_within_scope s)), due = Throughout \<rparr>"

definition p7_w :: state where
  "p7_w = \<lparr> action_within_scope = False \<rparr>"

definition p7_set :: "(nat, state, action) normset" where
  "p7_set = \<lparr> norms = [(1, (p7_n25)), (2, (p7_n31))], priority = [] \<rparr>"

theorem p7_contradiction: "coherent p7_w \<and> conflicting p7_set p7_w (Act_autonomously)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p7_set_def p7_w_def p7_n25_def p7_n31_def agent_all_def instruction_all_def content_all_def)

end
