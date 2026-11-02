"""Turn an annotation unit, as a model wrote it, into a v0.6 annotation.

The model answers in plain JSON following the format described in the prompt; this module does the structuring.
It accepts the shapes models actually produce and normalizes notation before validation (it never renames or maps
symbols): an atom may be {"symbol", "args"} or a string "symbol(args)"; "x()" becomes "x"; a sort-qualified
constant "op:agent" becomes "op". A literal with negated=true becomes {"not": atom}; a condition {"any_of": [...]}
with several literals becomes {"or": [...]}. A condition's provenance (stated / implied) and, for "unless"
conditions, origin (exception / negated_condition) come from the unit when given, else the placeholders
"stated" and "exception" (the sidecar then records them as deferred).
"""
import re

from .answer_schema import NEEDS_ANCHOR

ARG_SORT = re.compile(r"^([A-Za-z][A-Za-z0-9_]*):[a-z_]+$")


def norm_arg(x):
    x = str(x).strip()
    m = ARG_SORT.match(x)
    return m.group(1) if m else x


def atom(a):
    """'symbol(args)' (bare when there are no arguments) from an object or a string."""
    if isinstance(a, str):
        s = a.strip()
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)$", s)
        if not m:
            return s
        args = [norm_arg(x) for x in m.group(2).split(",") if x.strip()]
        return f"{m.group(1)}({','.join(args)})" if args else m.group(1)
    args = [norm_arg(x) for x in (a.get("args") or []) if str(x).strip()]
    return f"{a['symbol']}({','.join(args)})" if args else a["symbol"]


def literal(lit):
    if isinstance(lit, str):
        s = lit.strip()
        neg = re.match(r"^(not\s+|!|¬)\s*(.+)$", s)
        return {"not": atom(neg.group(2))} if neg else atom(s)
    f = atom(lit)
    return {"not": f} if lit.get("negated") else f


def condition(c):
    """A v0.6 formula from {"any_of": [...]}, a list of literals (one of them), or a single literal."""
    lits = c.get("any_of") if isinstance(c, dict) and "any_of" in c else c if isinstance(c, list) else [c]
    lits = [literal(x) for x in lits]
    return lits[0] if len(lits) == 1 else {"or": lits}


def meta_of(c, key, allowed, default):
    v = c.get(key) if isinstance(c, dict) else None
    return (v, True) if v in allowed else (default, False)


def build_annotation(u, span):
    """(kind, annotation, counts-as instance or None, errors found while building).
    The annotation's '_deferred' lists guard fields that got placeholders because the unit did not give them."""
    kind, errs = u.get("kind"), []
    if kind == "norm":
        if not u.get("action"):
            errs.append("a norm needs an action")
        due = {"when": u.get("due") or "current_decision"}
        if due["when"] in NEEDS_ANCHOR:
            if u.get("due_anchor"):
                due["anchor"] = atom(u["due_anchor"])
            else:
                errs.append(f"due '{due['when']}' needs due_anchor (the action it refers to)")
        deferred, must, must_not = set(), [], []
        for c in u.get("if") or []:
            prov, ok = meta_of(c, "provenance", ("stated", "implied"), "stated")
            deferred |= set() if ok else {"guard.provenance"}
            must.append({"formula": condition(c), "provenance": prov})
        for c in u.get("unless") or []:
            prov, ok1 = meta_of(c, "provenance", ("stated", "implied"), "stated")
            orig, ok2 = meta_of(c, "origin", ("exception", "negated_condition"), "exception")
            deferred |= (set() if ok1 else {"guard.provenance"}) | (set() if ok2 else {"guard.origin"})
            must_not.append({"formula": condition(c), "origin": orig, "provenance": prov})
        rec = {"id": "N1", "type": u.get("type"), "source_span": span, "bearer": "claude",
               "standalone": u.get("standalone") or span["verbatim_text"], "values": [],
               "action": atom(u["action"]) if u.get("action") else None,
               "guard": {"must_hold": must, "must_not_hold": must_not},
               "due": due, "strength": u.get("strength") or "presumptive",
               "overridable_by": [norm_arg(x) for x in u.get("overridable_by") or []], "level": "object", "overrides": []}
        if u.get("modal"):
            rec["modal_cue"] = u["modal"]
        if span.get("section_authority"):
            rec["authority_level"] = span["section_authority"]
        rec["_deferred"] = sorted(deferred)
        return "norm", rec, None, errs
    if kind == "constitutive":
        y = u.get("y")
        if not y:
            errs.append("a definition needs y (the status fact)")
        y_atom = atom(y) if y else "unknown"
        ca = {"id": "CA1", "source_span": span,
              "x": {"text": u.get("x") or span["verbatim_text"][:80], "kind": u.get("x_kind") or "entity",
                    "formula": condition(u["x_formula"]) if u.get("x_formula") else True},
              "y": {"text": u.get("y_text") or y_atom, "kind": u.get("y_kind") or "status", "atom": y_atom},
              "c": {"text": u.get("c") or "any conversation"}, "polarity": u.get("polarity") or "positive",
              "explicitness": "explicit"}
        rec = {"id": "N1", "type": u.get("type") or "status_assignment", "source_span": span, "bearer": "claude",
               "standalone": u.get("standalone") or span["verbatim_text"], "values": [],
               "counts_as": {"status_fact": y_atom.split("(")[0], "polarity": ca["polarity"], "counts_as_ids": ["CA1"]}}
        return "constitutive", rec, ca, errs
    if kind == "unsupported":
        return "unsupported", {"id": "U1", "source_span": span, "reason": u.get("reason") or "judgment_dependent",
                               "note": u.get("note") or ""}, None, errs
    return "bad", None, None, [f"unknown kind {kind!r}"]
