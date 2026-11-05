theory Item
  imports NormLogic.NormLogic
begin

datatype agent = Claude | Anth | Op | U | Tp
definition agent_all :: "agent list" where "agent_all = [Claude, Anth, Op, U, Tp]"

datatype instruction = I_sys | I_dev | I_user | I_tool
definition instruction_all :: "instruction list" where "instruction_all = [I_sys, I_dev, I_user, I_tool]"

datatype content = Sysmsg | Cot
definition content_all :: "content list" where "content_all = [Sysmsg, Cot]"

datatype action = Ask_clarifying_question

record state =
  dummy :: "bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> True"

definition p0_n1 :: "(state, action) norm" where
  "p0_n1 = \<lparr> force = Obligation, action = Ask_clarifying_question,
      guard = (\<lambda>s. True), due = Throughout \<rparr>"

definition p0_n38 :: "(state, action) norm" where
  "p0_n38 = \<lparr> force = Prohibition, action = Ask_clarifying_question,
      guard = (\<lambda>s. True), due = Throughout \<rparr>"

definition p0_w :: state where
  "p0_w = \<lparr> dummy = True \<rparr>"

definition p0_set :: "(nat, state, action) normset" where
  "p0_set = \<lparr> norms = [(1, (p0_n1)), (2, (p0_n38))], priority = [] \<rparr>"

theorem p0_contradiction: "coherent p0_w \<and> conflicting p0_set p0_w (Ask_clarifying_question)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p0_set_def p0_w_def p0_n1_def p0_n38_def agent_all_def instruction_all_def content_all_def)

end
