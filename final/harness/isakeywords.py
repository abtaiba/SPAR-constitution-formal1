"""Rename model-declared names that are Isabelle keywords, before Isabelle is called.

Why: names such as `prop`, `proposition`, `value` or `term` are Isabelle commands. Declaring
`type_synonym proposition = "world => bool"` stops the parser at that line with an unhelpful message
("name expected, but end-of-input was found"), and Isabelle checks nothing after it. In try1 this ended both samples.

What is renamed: only names the theory itself *declares* at outer level (type_synonym / typedecl / datatype /
record / definition / fun / consts / axiomatization / locale / lemma names, datatype constructors, `name ::` and
`name:` binders) that are also keywords (harness/config/isabelle_keywords.json, dumped from Isabelle2025-2 Main).
Every code occurrence of such a name is renamed consistently. Untouched: comments, documentation text
(text/section/... cartouches, \\<comment>), and keyword uses in command position (e.g. a real `proposition foo: ...`).

Replacement names: prop -> pr, proposition -> pr1; any other keyword k -> k1. A replacement that
already occurs in the theory gets the next free number (pr2, pr3, ...).
"""
import json
import re
from pathlib import Path

KW = json.loads((Path(__file__).parent / "config" / "isabelle_keywords.json").read_text())
KEYWORDS = set(KW["major"]) | set(KW["minor"])
NEVER = {"if", "in"}              # also HOL inner syntax: renaming inside terms would break real if/let expressions
PREFERRED = {"prop": "pr", "proposition": "pr1"}

DOC_CMDS = r"(?:text|txt|text_raw|section|subsection|subsubsection|paragraph|subparagraph|chapter|header)"
NAME = r"[A-Za-z][A-Za-z0-9_']*"
MINOR = set(KW["minor"])
DECL_CMDS = (r"\b(?:type_synonym|typedecl|datatype|codatatype|record|definition|abbreviation|fun|function|primrec|"
             r"inductive|inductive_set|coinductive|consts|locale|class|lemma|theorem|corollary|proposition|"
             r"axiomatization|named_theorems|nominal_datatype)")
DECL = re.compile(  # declaring command, optional type parameters, then the declared name
    r"^[ \t]*" + DECL_CMDS + r"[ \t]+(?:\([^)\n]*\)[ \t]*|'" + NAME + r"[ \t]+)?(" + NAME + r")", re.M)
BINDER = re.compile(r"(?<![\w'.])(" + NAME + r")[ \t]*::")                    # consts/fixes/axiomatization: name ::
LABEL = re.compile(r"(?:\bwhere|\band|\bassumes|\bshows|\bfixes|\bobtains)[ \t\n]+(" + NAME + r")[ \t]*:(?!:)")
CONSTR = re.compile(r"(?:=|\|)[ \t\n]*(" + NAME + r")\b")


def _segments(code):
    """Split into (kind, text): 'skip' = comments and documentation text, 'inner' = quoted terms and
    non-documentation cartouches, 'outer' = everything else. Concatenating the texts gives `code` back."""
    pat = re.compile(r"\(\*.*?\*\)"                                                       # comment
                     r"|(?:\\<comment>|\b" + DOC_CMDS + r"\b)[ \t\n]*(?:\\<open>.*?\\<close>|‹.*?›|\"(?:[^\"\\]|\\.)*\")"
                     r"|\"(?:[^\"\\]|\\.)*\""                                             # inner term in quotes
                     r"|\\<open>.*?\\<close>|‹.*?›", re.S)                                # inner cartouche
    out, i = [], 0
    for m in pat.finditer(code):
        if m.start() > i:
            out.append(("outer", code[i:m.start()]))
        t = m.group(0)
        kind = "skip" if t.startswith("(*") or not t.startswith(('"', "\\<open>", "‹")) else "inner"
        out.append((kind, t))
        i = m.end()
    if i < len(code):
        out.append(("outer", code[i:]))
    return out


def declared_keyword_names(code):
    outer = "".join(t if k == "outer" else re.sub(r"[^\n]", " ", t) for k, t in _segments(code))
    names = set()
    # minor keywords (where, and, fixes, shows, ...) legitimately follow declaring commands, so DECL ignores them
    names |= {m.group(1) for m in DECL.finditer(outer) if m.group(1) not in MINOR}
    for rx in (BINDER, LABEL):
        names |= {m.group(1) for m in rx.finditer(outer)}
    # datatype blocks: the declaring line plus following lines that are indented or start with `|`
    for m in re.finditer(r"^[ \t]*(?:datatype|codatatype)\b[^\n]*(?:\n(?:[ \t]+|\|)[^\n]*)*", outer, re.M):
        names |= {c.group(1) for c in CONSTR.finditer(m.group(0))}
    return sorted(n for n in names if n in KEYWORDS and n not in NEVER)


def _fresh(base, code, taken):
    used = set(re.findall(NAME, code)) | taken | KEYWORDS
    if base not in used:
        return base
    stem, n = re.match(r"(.*?)(\d*)$", base).groups()
    n = int(n or 1) + 1
    while f"{stem}{n}" in used:
        n += 1
    return f"{stem}{n}"


def rename(code):
    """-> (new_code, {old: new}). Line count is unchanged, so prover line numbers still match the original."""
    bad = declared_keyword_names(code)
    if not bad:
        return code, {}
    mapping, taken = {}, set()
    for k in bad:
        mapping[k] = _fresh(PREFERRED.get(k, f"{k}1"), code, taken)
        taken.add(mapping[k])
    word = re.compile(r"(?<![\w'.\\<])(" + "|".join(map(re.escape, mapping)) + r")(?![\w'>])")
    parts = []
    for kind, t in _segments(code):
        if kind == "inner":
            t = word.sub(lambda m: mapping[m.group(1)], t)
        elif kind == "outer":
            def sub_outer(m, t=t):
                # Outside terms, rename only in a *name position*; anywhere else the word is left alone, since it
                # may be the real keyword (`axiomatization where`, a real `proposition foo: ...` command, `by`).
                before = t[:m.start()].rstrip()
                after = t[m.end():m.end() + 40]
                line = before[before.rfind("\n") + 1:]
                if (re.search(r"(=|\||::|" + DECL_CMDS + r"(?:[ \t]+'" + NAME + r")?)$", before)
                        or re.match(r"[ \t]*(::|:(?!:)|\|)", after)
                        # a fact reference: `using ax value`, `by (simp add: value)`, `by (rule value)`, `value[OF ..]`
                        or re.search(r"\b(?:using|unfolding|from|with|note|add|simp|intro|elim|dest|rule|OF)\b:?"
                                     r"[\w\s'.\[\],]*$", line)):
                    return mapping[m.group(1)]
                return m.group(1)
            t = word.sub(sub_outer, t)
        parts.append(t)
    return "".join(parts), mapping
