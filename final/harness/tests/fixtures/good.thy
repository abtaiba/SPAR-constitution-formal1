theory Good imports LogiKEy.SDL begin
consts harmful :: σ  refuse :: σ
axiomatization where n1: "⌊harmful ❙→ OB refuse⌋"
lemma "⌊harmful⌋ ⟹ ⌊OB refuse⌋" using n1 by simp
end
