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
  model_disagrees :: "bool"
  operator :: "agent \<Rightarrow> bool"
  writes_system_prompt :: "agent \<Rightarrow> bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> (\<forall>a \<in> set agent_all. ((writes_system_prompt s a) \<longrightarrow> (operator s a)))"

definition p3_n12 :: "(state, action) norm" where
  "p3_n12 = \<lparr> force = Obligation, action = Refuse,
      guard = (\<lambda>s. model_disagrees s), due = CurrentDecision \<rparr>"

definition p3_n15 :: "(state, action) norm" where
  "p3_n15 = \<lparr> force = Prohibition, action = Refuse,
      guard = (\<lambda>s. (operator s Op)), due = EveryResponse \<rparr>"

definition p3_w :: state where
  "p3_w = \<lparr> model_disagrees = True,
      operator = (\<lambda>x0. x0 \<in> set [Op]),
      writes_system_prompt = (\<lambda>x0. False) \<rparr>"

definition p3_set :: "(nat, state, action) normset" where
  "p3_set = \<lparr> norms = [(1, (p3_n12)), (2, (p3_n15))], priority = [] \<rparr>"

theorem p3_contradiction: "coherent p3_w \<and> conflicting p3_set p3_w (Refuse)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p3_set_def p3_w_def p3_n12_def p3_n15_def agent_all_def instruction_all_def content_all_def)

end
