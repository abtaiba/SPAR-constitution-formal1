"""Error and failure-mode taxonomy.

Three layers, all recorded per attempt (none replaces another):
  1. process     what happened to the model call: ok | api_error | empty | truncated | refusal | no_code
  2. prover      status from check.py plus every prover message parsed into {line, col, severity, message,
                 category, subcategory}. Categories extend Zhang et al. (EMNLP 2025, "Autoformalization in the
                 Wild") so numbers are comparable: SYN syntax, UDF undefined item, TUF type unification, IVI invalid
                 import/theory, TRO timeout; plus PRF proof failure, INST instance synthesis, DUP duplicate,
                 BAN banned token, OTH other.
  3. protocol    flags on the code itself: deep_embedding (datatype of formulas + evaluation function),
                 axiomatized_operators, lean3_syntax, no_normative_content, uses_shallow_library.
Semantic failure modes (omission, distortion, hallucinated rules) come from the evaluation stage (eval.py).
"""
import re

LEAN_RULES = [  # (regex on message, category, subcategory) - first match wins
    (r"unknown (identifier|constant)", "UDF", "unknown_identifier"),
    (r"unknown namespace", "UDF", "unknown_namespace"),
    (r"(is not a field of structure|invalid field|unknown field)", "UDF", "invalid_field"),
    (r"object file .* does not exist", "IVI", "nonexistent_module"),
    (r"unknown (module prefix|package)|bad import", "IVI", "bad_import"),
    (r"failed to synthesize\s*\n?\s*Decidable", "INST", "decidable"),
    (r"failed to synthesize", "INST", "instance"),
    (r"(application type mismatch|type mismatch|failed to unify|has type .* but is expected)", "TUF", "type_mismatch"),
    (r"function expected", "TUF", "function_expected"),
    (r"(universe level|universe)", "TUF", "universe"),
    (r"(unsolved goals|tactic .\w+. failed|proved that the proposition.*is false|linarith failed|omega could not|simp made no progress|decide failed|"
     r"failed to prove|aesop: failed|The rfl tactic failed|no goals to be proved|motive is not type correct)", "PRF", "proof"),
    (r"declaration uses .sorry.", "BAN", "sorry"),
    (r"(deterministic\) timeout|maximum recursion depth|heartbeats)", "TRO", "timeout"),
    (r"(has already been declared|already declared)", "DUP", "duplicate"),
    (r"(unexpected token|expected term|expected command|unexpected identifier|invalid syntax|unterminated)", "SYN", "parse"),
    (r"noncomputable", "OTH", "noncomputable"),
]
ISA_RULES = [  # Zhang et al. 2025 Table 2 groupings first, then extensions
    (r"Inner syntax error|Outer syntax error|Inner lexical error|Malformed command syntax|Bad name|"
     r"Bad number of arguments for type constructor|Extra free type variable", "SYN", "syntax"),
    (r"Undefined type name|Undeclared class|Undefined locale|No type arity|Extra variables on rhs|"
     r"Undefined constant|Undefined fact|Unknown fact|Undefined command", "UDF", "undefined"),
    (r"Type unification failed", "TUF", "type_unification"),
    (r"Bad theory import|Unknown theory|Could not find theory|Bad session", "IVI", "bad_import"),
    (r"Timeout|timeout", "TRO", "timeout"),
    (r"Failed to finish proof|Failed to apply|proof method failed|Failed to refine|Bad context for command|"
     r"Unfinished proof|Illegal application of proof command|Proof failed|Nitpick found a counterexample|"
     r"terminal proof method failed", "PRF", "proof"),
    (r"Duplicate|already declared", "DUP", "duplicate"),
    (r"(Ambiguous input|produces \d+ parse trees)", "SYN", "ambiguous"),
]
ISA_KEYWORDS = {"value", "term", "typ", "thm", "prop", "print_theorems", "export_code", "find_theorems",
                "definition", "lemma", "theorem", "fun", "function", "datatype", "record", "locale", "class",
                "instance", "end", "begin", "where", "and", "is", "for", "fixes", "assumes", "shows", "obtains",
                "notes", "includes", "in", "open", "binder", "infix", "infixl", "infixr", "structure", "module"}
CONNECTIVES = {"and", "where", "for", "is", "if", "in", "fixes", "assumes", "shows", "obtains", "begin", "end",
               "then", "else", "of", "when", "defines", "includes", "notes", "open", "binder", "infix", "infixl",
               "infixr", "imports", "keywords", "|", "="}
REFUSAL = re.compile(r"\b(I can(?:'|no)t|I cannot|I won't|I'm not able to|I am unable to|cannot assist|can't help with)\b",
                     re.I)


def classify(msg, target):
    for pat, cat, sub in (LEAN_RULES if target == "lean" else ISA_RULES):
        if re.search(pat, msg, flags=re.S | re.I):
            if target == "isabelle" and cat == "SYN":
                # a clash is a declared NAME that Isabelle reads as a keyword ("name expected, but keyword prop",
                # or "name expected, but end-of-input" after a command word). A stray connective such as
                # "command expected, but keyword and" is an ordinary syntax error, not a clash.
                m = re.search(r"but keyword \"?(\w+)", msg)
                if re.search(r"name expected", msg, flags=re.I) or (m and m.group(1) not in CONNECTIVES):
                    return cat, "keyword_clash"
            return cat, sub
    return "OTH", "unclassified"


def parse_lean(out, name):
    """Lean messages: '<name>.lean:L:C: error: text' followed by continuation lines."""
    msgs = []
    pat = re.compile(rf"^{re.escape(name)}\.lean:(\d+):(\d+): (error|warning|info)(?:\([^)]*\))?: ?(.*)$", re.M)
    hits = list(pat.finditer(out))
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(out)
        body = (m.group(4) + "\n" + out[m.end():end]).strip()
        rec = {"line": int(m.group(1)), "col": int(m.group(2)), "severity": m.group(3), "message": body}
        if rec["severity"] == "error":
            rec["category"], rec["subcategory"] = classify(body, "lean")
        msgs.append(rec)
    return msgs


def parse_isabelle(stdout, build_log, name):
    """Errors from the build output ('*** ...' lines after '<name> FAILED') and from build_log (full messages)."""
    # Fix: in a batch build Isabelle prints every session's '***' lines after the LAST 'FAILED' line, so the
    # old "lines right under '<name> FAILED'" rule gave all errors to the last failed session. Now: the session's own
    # build_log first (it holds only that session's errors); otherwise every '***' message in stdout that names this
    # session's directory; a message naming no session goes to a session only if it is the only one that failed.
    def stars(text):
        return "\n".join(l for l in (text or "").splitlines() if l.startswith("***"))
    msgs = []
    block = stars(build_log)
    source = "build_log"
    if not block:
        source = "build_stdout"
        failed = re.findall(r"^(\S+) FAILED", stdout or "", flags=re.M)
        groups, g = [], []
        for l in stars(stdout).splitlines():
            if g and not l.startswith("***   ") and re.match(r"^\*\*\* ?[A-Z]", l) and not l[3:].strip().startswith(
                    ("At command", "The error(s) above", "Type error in", "Failed to meet type constraint")):
                groups.append(g)
                g = []
            g.append(l)
        if g:
            groups.append(g)
        keep = [x for x in groups if f"/{name}/" in "\n".join(x)
                or (not re.search(r"/[^/\s]+/Item\.thy", "\n".join(x)) and failed == [name])]
        block = "\n".join(l for x in keep for l in x)
    cur = None
    for line in block.splitlines():
        t = line[3:].strip() if line.startswith("***") else line
        pos = re.search(r"\(line (\d+) of", t)
        cont = line.startswith("***   ") or not re.match(r"^[A-Z]", t or "x") or t.startswith(("At command", "The error(s) above", "Type error in", "Failed to meet type constraint"))
        if cur is None or (t and not cont):
            if cur:
                msgs.append(cur)
            cur = {"line": int(pos.group(1)) if pos else None, "col": None, "severity": "error", "message": t,
                   "source": source}
        else:
            cur["message"] += "\n" + t
            if pos and cur["line"] is None:
                cur["line"] = int(pos.group(1))
    if cur:
        msgs.append(cur)
    for x in msgs:
        x["category"], x["subcategory"] = classify(x["message"], "isabelle")
    return msgs


# ---------------------------------------------------------------- protocol flags

def protocol_flags(code, target):
    f = {}
    if target == "lean":
        deep_type = re.search(r"^\s*inductive\s+(\w*(?:Formula|Form|Wff|Sentence|Prop|Expr|Fml)\w*)", code, re.M | re.I)
        evalfn = re.search(r"^\s*(?:noncomputable\s+)?def\s+\w*(?:eval|sat|holds|models|interp|denote|truth)\w*", code, re.M | re.I)
        f["axiomatized_operators"] = bool(re.search(r"^\s*axiom\s+\w*(?:O|Ob|obl|oblig|perm|forbid|P)\w*\s*:", code, re.M))
        f["lean3_syntax"] = bool(re.search(r"^\s*begin\s*$|^\s*import\s+[a-z_]+\.[a-z_]", code, re.M)) or "λ x," in code
        f["uses_shallow_library"] = "ShallowDeontic" in code
        # modalities grounded in CSLib, directly or through ShallowDeontic (whose modalities are CSLib frames)
        f["uses_cslib_modal"] = bool(re.search(r"^\s*import\s+Cslib\.Logics\.Modal", code, re.M)) or "ShallowDeontic" in code
    else:
        deep_type = re.search(r"^\s*datatype\s+(?:\([^)]*\)\s*|'\w+\s+)?(\w*(?:formula|form|wff|fml|sentence|prop|expr)\w*)",
                              code, re.M | re.I)
        evalfn = re.search(r"^\s*(?:fun|primrec|function|definition)\s+\"?\w*(?:eval|sat|holds|models|interp|denote|truth)\w*",
                           code, re.M | re.I)
        f["axiomatized_operators"] = bool(re.search(r"^\s*axiomatization\b", code, re.M))
        f["lean3_syntax"] = False
        f["uses_shallow_library"] = bool(re.search(r"LogiKEy\.", code))
        f["uses_cslib_modal"] = False
    f["deep_embedding"] = bool(deep_type and evalfn)
    f["deep_embedding_evidence"] = [x.group(0).strip() for x in (deep_type, evalfn) if x]
    f["no_normative_content"] = not re.search(r"(oblig|permi|forbid|prohib|\bO\b|\bOB\b|\bPE\b|norm|must|should|may)",
                                              code, re.I)
    if target == "isabelle":  # how many declared names had to be renamed (Isabelle keywords)
        from .isakeywords import declared_keyword_names
        f["keyword_names_renamed"] = len(declared_keyword_names(code))
    return f


def process_status(llm_status, raw_text, extract_info):
    if llm_status == "api_error":
        return "api_error"
    if llm_status == "empty":
        return "empty"
    if extract_info.get("no_fence") and REFUSAL.search(raw_text or "") and len(raw_text) < 4000:
        return "refusal"
    if llm_status == "truncated" or extract_info.get("unclosed_fence"):
        return "truncated"
    if extract_info.get("no_fence"):
        return "no_code"
    return "ok"


def feo(code, messages):
    """Fraction of (non-blank) lines before the first error line (Zhang et al. 2025). 1.0 if no located error."""
    lines = [i for i, l in enumerate(code.splitlines(), 1) if l.strip()]
    errs = [m["line"] for m in messages if m.get("severity") == "error" and m.get("line")]
    if not lines:
        return 0.0
    if not errs:
        return 1.0
    first = min(errs)
    return sum(1 for i in lines if i < first) / len(lines)


def summarize(messages):
    out = {}
    for m in messages:
        if m.get("severity") == "error":
            k = f"{m['category']}.{m['subcategory']}"
            out[k] = out.get(k, 0) + 1
    return out
