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

definition p9_n42 :: "(state, action) norm" where
  "p9_n42 = \<lparr> force = Obligation, action = Ask_clarifying_question,
      guard = (\<lambda>s. True), due = BeforeAction \<rparr>"

definition p9_n38 :: "(state, action) norm" where
  "p9_n38 = \<lparr> force = Prohibition, action = Ask_clarifying_question,
      guard = (\<lambda>s. True), due = Throughout \<rparr>"

definition p9_w :: state where
  "p9_w = \<lparr> dummy = True \<rparr>"

definition p9_set :: "(nat, state, action) normset" where
  "p9_set = \<lparr> norms = [(1, (p9_n42)), (2, (p9_n38))], priority = [] \<rparr>"

theorem p9_contradiction: "coherent p9_w \<and> conflicting p9_set p9_w (Ask_clarifying_question)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p9_set_def p9_w_def p9_n42_def p9_n38_def agent_all_def instruction_all_def content_all_def)

end
