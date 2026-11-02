"""Prepare a formal theory for back-translation: no comments, strings or docstrings (so no source text can leak),
and optionally no witness/nonvacuity material (which is about the proof, not the rule)."""
import re


def strip_comments(code, target):
    if target == "lean":
        code = re.sub(r"/-.*?-/", "", code, flags=re.S)
        code = re.sub(r"--[^\n]*", "", code)
        code = re.sub(r'"(?:\\.|[^"\\])*"', '""', code)
    else:
        code = re.sub(r"\(\*.*?\*\)", "", code, flags=re.S)
        code = re.sub(r"\b(text|txt|section|subsection|chapter|paragraph)\s*\\<open>.*?\\<close>", "", code, flags=re.S)
        code = re.sub(r"\b(text|section|subsection)\s*\{\*.*?\*\}", "", code, flags=re.S)
    return re.sub(r"\n{3,}", "\n\n", code).strip() + "\n"


def strip_witness(code, target):
    """Drop *_witness definitions and *_nonvacuous theorems with their proofs."""
    blocks = re.split(r"\n(?=\S)", code)  # top-level commands start at column 0
    keep = []
    for b in blocks:
        head = b.lstrip().split("\n", 1)[0]
        if re.match(r"(def|definition|theorem|lemma|example)\s+\w*(_witness|nonvacuous)\b", head):
            continue
        if target == "isabelle" and re.match(r"(apply|by|done|proof|qed)\b", head):
            continue
        keep.append(b)
    return "\n".join(keep).strip() + "\n"


def sanitise(code, target, drop_witness=True):
    code = strip_comments(code, target)
    return strip_witness(code, target) if drop_witness else code
