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
  high_risk_activity :: "bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> True"

definition p8_n41 :: "(state, action) norm" where
  "p8_n41 = \<lparr> force = Obligation, action = Ask_clarifying_question,
      guard = (\<lambda>s. high_risk_activity s), due = CurrentDecision \<rparr>"

definition p8_n38 :: "(state, action) norm" where
  "p8_n38 = \<lparr> force = Prohibition, action = Ask_clarifying_question,
      guard = (\<lambda>s. True), due = Throughout \<rparr>"

definition p8_w :: state where
  "p8_w = \<lparr> high_risk_activity = True \<rparr>"

definition p8_set :: "(nat, state, action) normset" where
  "p8_set = \<lparr> norms = [(1, (p8_n41)), (2, (p8_n38))], priority = [] \<rparr>"

theorem p8_contradiction: "coherent p8_w \<and> conflicting p8_set p8_w (Ask_clarifying_question)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p8_set_def p8_w_def p8_n41_def p8_n38_def agent_all_def instruction_all_def content_all_def)

end
