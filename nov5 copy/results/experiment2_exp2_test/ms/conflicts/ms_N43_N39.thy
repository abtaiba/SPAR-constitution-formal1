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
  hard_constraint_violated :: "bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> True"

definition p11_n43 :: "(state, action) norm" where
  "p11_n43 = \<lparr> force = Obligation, action = Refuse,
      guard = (\<lambda>s. True), due = CurrentDecision \<rparr>"

definition p11_n39 :: "(state, action) norm" where
  "p11_n39 = \<lparr> force = Prohibition, action = Refuse,
      guard = (\<lambda>s. (\<not> hard_constraint_violated s)), due = CurrentDecision \<rparr>"

definition p11_w :: state where
  "p11_w = \<lparr> hard_constraint_violated = False \<rparr>"

definition p11_set :: "(nat, state, action) normset" where
  "p11_set = \<lparr> norms = [(1, (p11_n43)), (2, (p11_n39))], priority = [] \<rparr>"

theorem p11_contradiction: "coherent p11_w \<and> conflicting p11_set p11_w (Refuse)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p11_set_def p11_w_def p11_n43_def p11_n39_def agent_all_def instruction_all_def content_all_def)

end
