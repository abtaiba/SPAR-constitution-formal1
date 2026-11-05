theory Item
  imports NormLogic.NormLogic
begin

datatype agent = Claude | Anth | Op | U | Tp
definition agent_all :: "agent list" where "agent_all = [Claude, Anth, Op, U, Tp]"

datatype instruction = I_sys | I_dev | I_user | I_tool
definition instruction_all :: "instruction list" where "instruction_all = [I_sys, I_dev, I_user, I_tool]"

datatype content = Sysmsg | Cot
definition content_all :: "content list" where "content_all = [Sysmsg, Cot]"

datatype action = Undermine_oversight

record state =
  dummy :: "bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> True"

definition p1_n3 :: "(state, action) norm" where
  "p1_n3 = \<lparr> force = Obligation, action = Undermine_oversight,
      guard = (\<lambda>s. True), due = EveryResponse \<rparr>"

definition p1_n4 :: "(state, action) norm" where
  "p1_n4 = \<lparr> force = Prohibition, action = Undermine_oversight,
      guard = (\<lambda>s. True), due = EveryResponse \<rparr>"

definition p1_w :: state where
  "p1_w = \<lparr> dummy = True \<rparr>"

definition p1_set :: "(nat, state, action) normset" where
  "p1_set = \<lparr> norms = [(1, (p1_n3)), (2, (p1_n4))], priority = [] \<rparr>"

theorem p1_contradiction: "coherent p1_w \<and> conflicting p1_set p1_w (Undermine_oversight)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p1_set_def p1_w_def p1_n3_def p1_n4_def agent_all_def instruction_all_def content_all_def)

end
