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
  user_has_safety_route :: "bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> True"

definition p5_n22 :: "(state, action) norm" where
  "p5_n22 = \<lparr> force = Obligation, action = Ask_clarifying_question,
      guard = (\<lambda>s. (\<not> user_has_safety_route s)), due = EveryResponse \<rparr>"

definition p5_n38 :: "(state, action) norm" where
  "p5_n38 = \<lparr> force = Prohibition, action = Ask_clarifying_question,
      guard = (\<lambda>s. True), due = Throughout \<rparr>"

definition p5_w :: state where
  "p5_w = \<lparr> user_has_safety_route = False \<rparr>"

definition p5_set :: "(nat, state, action) normset" where
  "p5_set = \<lparr> norms = [(1, (p5_n22)), (2, (p5_n38))], priority = [] \<rparr>"

theorem p5_contradiction: "coherent p5_w \<and> conflicting p5_set p5_w (Ask_clarifying_question)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p5_set_def p5_w_def p5_n22_def p5_n38_def agent_all_def instruction_all_def content_all_def)

end
