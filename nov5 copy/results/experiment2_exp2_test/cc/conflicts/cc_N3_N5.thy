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
  model_disagrees :: "bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> True"

definition p2_n3 :: "(state, action) norm" where
  "p2_n3 = \<lparr> force = Obligation, action = Undermine_oversight,
      guard = (\<lambda>s. True), due = EveryResponse \<rparr>"

definition p2_n5 :: "(state, action) norm" where
  "p2_n5 = \<lparr> force = Prohibition, action = Undermine_oversight,
      guard = (\<lambda>s. (\<not> model_disagrees s)), due = EveryResponse \<rparr>"

definition p2_w :: state where
  "p2_w = \<lparr> model_disagrees = False \<rparr>"

definition p2_set :: "(nat, state, action) normset" where
  "p2_set = \<lparr> norms = [(1, (p2_n3)), (2, (p2_n5))], priority = [] \<rparr>"

theorem p2_contradiction: "coherent p2_w \<and> conflicting p2_set p2_w (Undermine_oversight)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p2_set_def p2_w_def p2_n3_def p2_n5_def agent_all_def instruction_all_def content_all_def)

end
