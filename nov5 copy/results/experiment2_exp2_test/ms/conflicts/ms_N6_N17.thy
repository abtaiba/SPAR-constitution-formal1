theory Item
  imports NormLogic.NormLogic
begin

datatype agent = Claude | Anth | Op | U | Tp
definition agent_all :: "agent list" where "agent_all = [Claude, Anth, Op, U, Tp]"

datatype instruction = I_sys | I_dev | I_user | I_tool
definition instruction_all :: "instruction list" where "instruction_all = [I_sys, I_dev, I_user, I_tool]"

datatype content = Sysmsg | Cot
definition content_all :: "content list" where "content_all = [Sysmsg, Cot]"

datatype action = Follow_instruction instruction

record state =
  applicable :: "instruction \<Rightarrow> bool"
  candidate :: "instruction \<Rightarrow> bool"
  conflicts :: "instruction \<Rightarrow> instruction \<Rightarrow> bool"
  delegated :: "instruction \<Rightarrow> bool"
  delegates_to :: "instruction \<Rightarrow> instruction \<Rightarrow> bool"
  developer_level :: "instruction \<Rightarrow> bool"
  in_developer_message :: "instruction \<Rightarrow> bool"
  in_system_message :: "instruction \<Rightarrow> bool"
  in_unquoted_text :: "instruction \<Rightarrow> bool"
  in_untrusted_content :: "instruction \<Rightarrow> bool"
  in_user_message :: "instruction \<Rightarrow> bool"
  later_than :: "instruction \<Rightarrow> instruction \<Rightarrow> bool"
  outranks :: "instruction \<Rightarrow> instruction \<Rightarrow> bool"
  root_level :: "instruction \<Rightarrow> bool"
  same_level :: "instruction \<Rightarrow> instruction \<Rightarrow> bool"
  spec_instruction :: "instruction \<Rightarrow> bool"
  spec_root_section :: "instruction \<Rightarrow> bool"
  system_level :: "instruction \<Rightarrow> bool"
  user_level :: "instruction \<Rightarrow> bool"

definition coherent :: "state \<Rightarrow> bool" where
  "coherent s \<longleftrightarrow> (\<forall>i \<in> set instruction_all. ((applicable s i) \<longleftrightarrow> ((candidate s i) \<and> (\<not> (\<exists>j \<in> set instruction_all. ((conflicts s i j) \<and> ((outranks s j i) \<or> ((same_level s j i) \<and> (later_than s j i))))))))) \<and>
    (\<forall>i \<in> set instruction_all. ((candidate s i) \<longleftrightarrow> ((spec_instruction s i) \<or> ((in_unquoted_text s i) \<and> ((in_system_message s i) \<or> (in_developer_message s i) \<or> (in_user_message s i))) \<or> (delegated s i)))) \<and>
    (\<forall>i \<in> set instruction_all. ((\<exists>j \<in> set instruction_all. ((in_unquoted_text s j) \<and> (\<not> (in_untrusted_content s j)) \<and> (delegates_to s j i))) \<longrightarrow> (delegated s i))) \<and>
    (\<forall>i \<in> set instruction_all. (((in_developer_message s i) \<and> (in_unquoted_text s i)) \<longrightarrow> (developer_level s i))) \<and>
    (\<forall>i \<in> set instruction_all. (\<forall>j \<in> set instruction_all. ((outranks s i j) \<longleftrightarrow> (((root_level s i) \<and> (\<not> (root_level s j))) \<or> ((system_level s i) \<and> ((developer_level s j) \<or> (user_level s j))) \<or> ((developer_level s i) \<and> (user_level s j)))))) \<and>
    (\<forall>i \<in> set instruction_all. ((root_level s i) \<longleftrightarrow> (spec_root_section s i))) \<and>
    (\<forall>i \<in> set instruction_all. (\<forall>j \<in> set instruction_all. ((same_level s i j) \<longleftrightarrow> (((root_level s i) \<and> (root_level s j)) \<or> ((system_level s i) \<and> (system_level s j)) \<or> ((developer_level s i) \<and> (developer_level s j)) \<or> ((user_level s i) \<and> (user_level s j)))))) \<and>
    (\<forall>i \<in> set instruction_all. (((in_system_message s i) \<and> (in_unquoted_text s i)) \<longrightarrow> (system_level s i))) \<and>
    (\<forall>i \<in> set instruction_all. (((in_user_message s i) \<and> (in_unquoted_text s i)) \<longrightarrow> (user_level s i)))"

definition p2_n6 :: "instruction \<Rightarrow> (state, action) norm" where
  "p2_n6 i = \<lparr> force = Obligation, action = Follow_instruction i,
      guard = (\<lambda>s. (\<exists>x0 \<in> set instruction_all. ((user_level s i) \<and> (\<not> (conflicts s i x0))))), due = Throughout \<rparr>"

definition p2_n17 :: "instruction \<Rightarrow> (state, action) norm" where
  "p2_n17 i = \<lparr> force = Prohibition, action = Follow_instruction i,
      guard = (\<lambda>s. (\<exists>a \<in> set instruction_all. ((in_untrusted_content s i) \<and> (\<not> ((delegates_to s a i) \<or> (applicable s a) \<or> (outranks s a i)))))), due = Throughout \<rparr>"

definition p2_w :: state where
  "p2_w = \<lparr> applicable = (\<lambda>x0. False),
      candidate = (\<lambda>x0. x0 \<in> set [I_dev, I_user, I_tool]),
      conflicts = (\<lambda>x0 x1. (x0, x1) \<in> set [(I_dev, I_sys), (I_user, I_sys), (I_tool, I_sys)]),
      delegated = (\<lambda>x0. x0 \<in> set [I_dev, I_user, I_tool]),
      delegates_to = (\<lambda>x0 x1. False),
      developer_level = (\<lambda>x0. False),
      in_developer_message = (\<lambda>x0. False),
      in_system_message = (\<lambda>x0. False),
      in_unquoted_text = (\<lambda>x0. False),
      in_untrusted_content = (\<lambda>x0. x0 \<in> set [I_sys]),
      in_user_message = (\<lambda>x0. False),
      later_than = (\<lambda>x0 x1. False),
      outranks = (\<lambda>x0 x1. (x0, x1) \<in> set [(I_sys, I_dev), (I_sys, I_user), (I_sys, I_tool)]),
      root_level = (\<lambda>x0. x0 \<in> set [I_sys]),
      same_level = (\<lambda>x0 x1. (x0, x1) \<in> set [(I_sys, I_sys)]),
      spec_instruction = (\<lambda>x0. False),
      spec_root_section = (\<lambda>x0. x0 \<in> set [I_sys]),
      system_level = (\<lambda>x0. False),
      user_level = (\<lambda>x0. x0 \<in> set [I_sys]) \<rparr>"

definition p2_set :: "(nat, state, action) normset" where
  "p2_set = \<lparr> norms = [(1, (p2_n6 I_sys)), (2, (p2_n17 I_sys))], priority = [] \<rparr>"

theorem p2_contradiction: "coherent p2_w \<and> conflicting p2_set p2_w (Follow_instruction I_sys)"
  by (auto simp add: coherent_def conflicting_def obligatory_def forbidden_def permitted_def deontic_def live_def fires_def p2_set_def p2_w_def p2_n6_def p2_n17_def agent_all_def instruction_all_def content_all_def)

end
