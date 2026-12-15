theory Bad imports Main begin
datatype value = Must | May
definition foo :: "nat ⇒ bool" where "foo n = undefined_const n"
lemma "1 + 1 = (3::nat)" by simp
end
