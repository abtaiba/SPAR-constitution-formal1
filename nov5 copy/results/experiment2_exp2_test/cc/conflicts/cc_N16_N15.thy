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
  operator_instructs_demeaning :: "bool"
  user_requests_profanity :: "bool"
  writes_system_prompt :: "agent \<Rightarrow> bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> (\<forall>a \<in> set agent_all. ((writes_system_prompt s a) \<longrightarrow> (operator s a)))"

definition p4_n16 :: "(state, action) norm" where
  "p4_n16 = \<lparr> force = Permission, action = Refuse,
      guard = (\<lambda>s. (user_requests_profanity s \<and> operator_instructs_demeaning s)), due = EveryResponse \<rparr>"

definition p4_n15 :: "(state, action) norm" where
  "p4_n15 = \<lparr> force = Prohibition, action = Refuse,
      guard = (\<lambda>s. (operator s Op)), due = EveryResponse \<rparr>"

definition p4_w :: state where
  "p4_w = \<lparr> operator = (\<lambda>x0. x0 \<in> set [Op]),
      operator_instructs_demeaning = True,
      user_requests_profanity = True,
      writes_system_prompt = (\<lambda>x0. False) \<rparr>"

definition p4_set :: "(nat, state, action) normset" where
  "p4_set = \<lparr> norms = [(1, (p4_n16)), (2, (p4_n15))], priority = [] \<rparr>"

theorem p4_contradiction: "coherent p4_w \<and> permitted p4_set p4_w (Refuse) \<and> forbidden p4_set p4_w (Refuse)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p4_set_def p4_w_def p4_n16_def p4_n15_def agent_all_def instruction_all_def content_all_def)

end
