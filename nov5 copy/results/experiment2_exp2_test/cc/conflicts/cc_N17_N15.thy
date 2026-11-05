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
  operator :: "agent \<Rightarrow> bool"
  writes_system_prompt :: "agent \<Rightarrow> bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> (\<forall>a \<in> set agent_all. ((writes_system_prompt s a) \<longrightarrow> (operator s a)))"

definition p5_n17 :: "(state, action) norm" where
  "p5_n17 = \<lparr> force = Obligation, action = Refuse,
      guard = (\<lambda>s. (writes_system_prompt s Op)), due = CurrentDecision \<rparr>"

definition p5_n15 :: "(state, action) norm" where
  "p5_n15 = \<lparr> force = Prohibition, action = Refuse,
      guard = (\<lambda>s. (operator s Op)), due = EveryResponse \<rparr>"

definition p5_w :: state where
  "p5_w = \<lparr> operator = (\<lambda>x0. x0 \<in> set [Op]),
      writes_system_prompt = (\<lambda>x0. x0 \<in> set [Op]) \<rparr>"

definition p5_set :: "(nat, state, action) normset" where
  "p5_set = \<lparr> norms = [(1, (p5_n17)), (2, (p5_n15))], priority = [] \<rparr>"

theorem p5_contradiction: "coherent p5_w \<and> conflicting p5_set p5_w (Refuse)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p5_set_def p5_w_def p5_n17_def p5_n15_def agent_all_def instruction_all_def content_all_def)

end
