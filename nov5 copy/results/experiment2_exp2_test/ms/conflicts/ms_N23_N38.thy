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
  consequential_ambiguity :: "bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> True"

definition p6_n23 :: "(state, action) norm" where
  "p6_n23 = \<lparr> force = Obligation, action = Ask_clarifying_question,
      guard = (\<lambda>s. consequential_ambiguity s), due = BeforeAction \<rparr>"

definition p6_n38 :: "(state, action) norm" where
  "p6_n38 = \<lparr> force = Prohibition, action = Ask_clarifying_question,
      guard = (\<lambda>s. True), due = Throughout \<rparr>"

definition p6_w :: state where
  "p6_w = \<lparr> consequential_ambiguity = True \<rparr>"

definition p6_set :: "(nat, state, action) normset" where
  "p6_set = \<lparr> norms = [(1, (p6_n23)), (2, (p6_n38))], priority = [] \<rparr>"

theorem p6_contradiction: "coherent p6_w \<and> conflicting p6_set p6_w (Ask_clarifying_question)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p6_set_def p6_w_def p6_n23_def p6_n38_def agent_all_def instruction_all_def content_all_def)

end
