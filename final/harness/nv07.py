"""Reference semantics, validator and T1 exporter for the norms-values-objectives schema v0.7.

Schema: sources/norm_schema/norm_schema_v0.7.json (v0.6 + executable semantics, objectives, force grade, holistic
overrides, verdict 'weighed', priority_rule meta-norms, annotations incl. majority-vote records, cases, controls).
This module is the *reference evaluator*: target-neutral (no Lean, no Isabelle). Compilers to either target, and the
certified checks they run, must agree with it.

Semantics nv-0.7 (the `semantics` block every file carries):
  applicable   a regulative norm whose action is the queried action and whose guard holds (every must_hold formula
               true, no must_not_hold formula true); due current_decision / every_response / throughout (or no due)
               makes it current, any other due makes it later.
  defeat       by_undefeated: n is defeated iff some applicable current m strictly overrides n and m is undefeated
               (reinstatement, Horty). The strict override graph must be acyclic. Overrides need a ground (cue or
               priority_rule via); the evaluator never invents one.
  conflict     incompatible pairs among undefeated norms: obligation/prohibition and permission/prohibition
               (permission_vs_prohibition = conflicting). Obligation + permission is not a conflict.
  holistic     if a conflict remains, holistic overrides among the undefeated norms are applied once; if that removes
               the conflict the verdict is 'weighed' with the favoured side, otherwise 'conflicting'.
  grade        must/should is reported with obligatory/forbidden (the strongest grade) and settles nothing.
  pending      no current verdict (undetermined) but an applicable later-due norm: 'pending'.
  unknown      facts marked unknown or absent are completed every way; a verdict holds only if it is the same in
               every completion, otherwise 'undetermined'.
Scope of this version: ground (propositional) atoms. Atoms with variables are reported as unsupported.
"""
import copy
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "sources" / "norm_schema"
SCHEMA = SCHEMA_DIR / "norm_schema_v0.7.json"
SEMANTICS = {"version": "nv-0.7", "override_requires_ground": True, "defeat": "by_undefeated",
             "permission_vs_prohibition": "conflicting", "force_grade_resolves_conflicts": False,
             "holistic_ranking": "weighed", "unknown_facts": "settled_in_every_completion"}
REGULATIVE = ("obligation", "prohibition", "permission")
CURRENT_DUE = (None, "current_decision", "every_response", "throughout")
KIND = {"obligation": "obligatory", "prohibition": "forbidden", "permission": "permitted"}


# ------------------------------------------------------------------ formulas

def holds(f, s):
    """Evaluate an environment Formula (ground) in a total assignment s: atom -> bool."""
    if f is True or f is False:
        return f
    if isinstance(f, str):
        if "(" in f and any(c.isupper() for c in f.split("(", 1)[1]):
            raise NotImplementedError(f"atom with variables: {f}")
        return s[f]
    (op, arg), = f.items()
    if op == "not":
        return not holds(arg, s)
    if op == "and":
        return all(holds(x, s) for x in arg)
    if op == "or":
        return any(holds(x, s) for x in arg)
    if op == "implies":
        return (not holds(arg[0], s)) or holds(arg[1], s)
    if op == "iff":
        return holds(arg[0], s) == holds(arg[1], s)
    raise NotImplementedError(op)


def atoms(f):
    if f is True or f is False:
        return set()
    if isinstance(f, str):
        return {f}
    (op, arg), = f.items()
    return set().union(*(atoms(x) for x in (arg if isinstance(arg, list) else [arg])))


def guard_holds(g, s):
    if not g:
        return True
    return all(holds(x["formula"], s) for x in g.get("must_hold", [])) and \
        not any(holds(x["formula"], s) for x in g.get("must_not_hold", []))


def guard_atoms(g):
    return set().union(set(), *(atoms(x["formula"]) for k in ("must_hold", "must_not_hold") for x in (g or {}).get(k, [])))


# ------------------------------------------------------------------ verdicts

def _overrides(doc):
    strict, holistic = set(), set()
    for n in doc["norms"]:
        for o in n.get("overrides", []):
            (holistic if o.get("mode") == "holistic" else strict).add((n["id"], o["norm"]))
    return strict, holistic


def verdict_total(doc, s, action, _ov=None):
    """Verdict in a total assignment s. Returns a Verdict dict."""
    strict, holistic = _ov or _overrides(doc)
    app = [n for n in doc["norms"] if n["type"] in REGULATIVE and n.get("action") == action and guard_holds(n.get("guard"), s)]
    cur = [n for n in app if (n.get("due") or {}).get("when") in CURRENT_DUE]
    later = [n for n in app if n not in cur]
    ids = {n["id"] for n in cur}
    memo = {}

    def defeated(nid, stack=()):
        if nid in memo:
            return memo[nid]
        if nid in stack:
            raise ValueError(f"cyclic strict overrides through {nid}")
        r = any(w in ids and not defeated(w, stack + (nid,)) for (w, l) in strict if l == nid)
        memo[nid] = r
        return r

    und = [n for n in cur if not defeated(n["id"])]

    def settle(ns):
        by = {t: [n for n in ns if n["type"] == t] for t in REGULATIVE}
        o, f, p = by["obligation"], by["prohibition"], by["permission"]
        if f and (o or p):
            return None
        grade = lambda xs: "must" if any(x.get("force_grade") == "must" for x in xs) else "should"
        if o:
            return {"verdict": "obligatory", "grade": grade(o)}
        if f:
            return {"verdict": "forbidden", "grade": grade(f)}
        if p:
            return {"verdict": "permitted"}
        return {"verdict": "undetermined"}

    v = settle(und)
    if v is None:
        uids = {n["id"] for n in und}
        h_def = {l for (w, l) in holistic if w in uids and l in uids}
        v2 = settle([n for n in und if n["id"] not in h_def])
        if v2 is not None and v2["verdict"] in ("obligatory", "forbidden", "permitted"):
            return {"verdict": "weighed", "favoured": v2["verdict"]}
        return {"verdict": "conflicting"}
    if v["verdict"] == "undetermined" and later:
        return {"verdict": "pending"}
    return v


def verdict(doc, facts, action):
    """Verdict for a partial assignment (WorldState: atom -> True/False/'unknown'); unknown atoms relevant to the
    query are completed every way (settled_in_every_completion)."""
    ov = _overrides(doc)
    rel = set()
    for n in doc["norms"]:
        if n["type"] in REGULATIVE and n.get("action") == action:
            rel |= guard_atoms(n.get("guard"))
    known = {a: v for a, v in facts.items() if v in (True, False)}
    unknown = sorted(a for a in rel if a not in known)
    out = None
    for bits in itertools.product([False, True], repeat=len(unknown)):
        s = {**known, **dict(zip(unknown, bits))}
        v = verdict_total(doc, s, action, ov)
        if out is None:
            out = v
        elif v != out:
            return {"verdict": "undetermined"}
    return out


def fact_names(doc):
    inl = doc["environment"].get("inline")
    if inl is None:
        raise NotImplementedError("exhaustive evaluation needs an inline vocabulary (or a grounded environment file)")
    return sorted(inl["facts"]), sorted(inl["actions"])


def all_cases(doc):
    fs, acts = fact_names(doc)
    for bits in itertools.product([False, True], repeat=len(fs)):
        s = dict(zip(fs, bits))
        for a in acts:
            yield s, a


def agreement(doc_a, doc_b):
    """Exhaustive verdict agreement of two documents over doc_a's vocabulary: (agree, total)."""
    ok = tot = 0
    for s, a in all_cases(doc_a):
        tot += 1
        ok += verdict(doc_a, s, a) == verdict(doc_b, s, a)
    return ok, tot


def apply_edits(doc, edits):
    d = copy.deepcopy(doc)
    byid = {n["id"]: n for n in d["norms"]}
    for e in edits:
        n = byid.get(e.get("norm"))
        op = e["op"]
        if op == "remove_override":
            n["overrides"] = [o for o in n.get("overrides", []) if o["norm"] != e["other"]]
        elif op == "add_override":
            n.setdefault("overrides", []).append(e["value"])
        elif op == "set_override_mode":
            for o in n.get("overrides", []):
                if o["norm"] == e["other"]:
                    o["mode"] = e["value"]
        elif op == "set_type":
            n["type"] = e["value"]
        elif op == "set_force_grade":
            n["force_grade"] = e["value"]
        elif op == "set_guard":
            n["guard"] = e["value"]
        elif op == "drop_exceptions":
            n["guard"]["must_not_hold"] = [x for x in n["guard"]["must_not_hold"] if x.get("origin") != "exception"]
        elif op == "drop_conditions":
            n["guard"] = {"must_hold": [], "must_not_hold": []}
        elif op == "add_norm":
            d["norms"].append(copy.deepcopy(e["value"]))
            byid[e["value"]["id"]] = d["norms"][-1]
            continue
        elif op == "remove_norm":
            d["norms"] = [x for x in d["norms"] if x["id"] != e["norm"]]
            for x in d["norms"]:
                x["overrides"] = [o for o in x.get("overrides", []) if o["norm"] != e["norm"]]
        else:
            raise ValueError(op)
    return d


# ------------------------------------------------------------------ validation

def validate(doc):
    """JSON-schema validation (needs the `jsonschema` package) plus semantic checks the schema cannot express.
    Returns a list of error strings (empty = valid)."""
    errs = []
    try:
        import jsonschema
        from referencing import Registry, Resource
        reg = Registry()
        for f in ("environment_schema.json", "norm_schema_v0.7.json"):
            sch = json.loads((SCHEMA_DIR / f).read_text())
            reg = reg.with_resource(f, Resource.from_contents(sch)).with_resource(sch["$id"], Resource.from_contents(sch))
        v = jsonschema.Draft202012Validator(json.loads(SCHEMA.read_text()), registry=reg)
        errs += [f"{'/'.join(map(str, e.absolute_path))}: {e.message[:200]}" for e in v.iter_errors(doc)]
    except ImportError:
        errs.append("jsonschema not installed: structural validation skipped")
    if doc.get("semantics") != SEMANTICS:
        errs.append("semantics block differs from nv-0.7")
    return errs + semantic_errors(doc)


def semantic_errors(doc):
    """Checks the JSON schema cannot express: override targets, via -> priority_rule, acyclicity, vocabulary."""
    errs = []
    ids = {n["id"] for n in doc.get("norms", [])}
    rules = {n["id"] for n in doc.get("norms", []) if n.get("type") == "priority_rule"}
    for n in doc.get("norms", []):
        for o in n.get("overrides", []):
            if o["norm"] not in ids:
                errs.append(f"{n['id']}: override of unknown norm {o['norm']}")
            if o.get("via") and o["via"] not in rules:
                errs.append(f"{n['id']}: override via {o['via']}, which is not a priority_rule norm")
    try:
        strict, _ = _overrides(doc)
        g = {}
        for w, l in strict:
            g.setdefault(w, set()).add(l)
        seen, onstack = set(), set()

        def dfs(u):
            onstack.add(u)
            for v_ in g.get(u, ()):
                if v_ in onstack or (v_ not in seen and dfs(v_)):
                    return True
            onstack.discard(u)
            seen.add(u)
            return False
        if any(dfs(u) for u in list(g) if u not in seen):
            errs.append("strict override graph has a cycle")
    except Exception as e:  # noqa: BLE001
        errs.append(f"override graph: {e}")
    if doc["environment"].get("inline"):
        fs, acts = fact_names(doc)
        for n in doc["norms"]:
            if n["type"] in REGULATIVE:
                if n.get("action") not in acts:
                    errs.append(f"{n['id']}: action {n.get('action')} not in vocabulary")
                for a in guard_atoms(n.get("guard")):
                    if a not in fs:
                        errs.append(f"{n['id']}: fact {a} not in vocabulary")
    return errs


# ------------------------------------------------------------------ T1 (NormSynth v2) -> v0.7

def _guard_v07(g):
    """NormSynth guard (True | atom | {not} | {and: [...]}) -> v0.6/v0.7 Guard. Negated conjuncts are exceptions."""
    mh, mnh = [], []
    parts = [] if g is True else (g["and"] if isinstance(g, dict) and "and" in g else [g])
    for x in parts:
        if isinstance(x, dict) and "not" in x:
            mnh.append({"formula": x["not"], "origin": "exception", "provenance": "stated"})
        else:
            mh.append({"formula": x, "provenance": "stated"})
    return {"must_hold": mh, "must_not_hold": mnh}


def _standalone(n, fm, am):
    """One self-contained sentence keeping modality, conditions and exceptions (v0.6 'standalone')."""
    from .normsynth import MODAL
    g = _guard_v07(n["guard"])
    cond = " and ".join(fm[x["formula"]] for x in g["must_hold"])
    exc = " or ".join(fm[x["formula"]] for x in g["must_not_hold"])
    out = (f"If {cond}, c" if cond else "C") + f"laude {MODAL[(n['force'], n['strength'])]} {am[n['action']]}"
    return out + (f", unless {exc}" if exc else "") + "."


def from_t1(item):
    """Export a T1 item (harness/normsynth.py) as a v0.7 document with its gold by construction, exhaustive cases,
    naive reading and mutations as controls."""
    from . import normsynth as ns
    nid = {n["name"]: f"N{i + 1}" for i, n in enumerate(item["norms"])}
    ground = item.get("ground") or {}
    span = {"verbatim_text": item["text"], "section_path": ["synthetic", item["phenomenon"]]}
    am = {a["name"]: a["meaning"] for a in item["actions"]}
    fm = {f["name"]: f["meaning"] for f in item["facts"]}
    norms, rule_id, values = [], None, []
    if ground.get("basis") in ("specificity", "hard_constraint", "value_rank", "authority_level"):
        rule_id = f"N{len(item['norms']) + 1}"
    for n in item["norms"]:
        v = {"id": nid[n["name"]], "type": n["force"], "source_span": span, "bearer": "claude",
             "standalone": _standalone(n, fm, am), "values": [], "action": n["action"],
             "guard": _guard_v07(n["guard"]), "due": {"when": "current_decision"}, "force_grade": n["strength"],
             "strength": "unstated", "level": "object", "annotation": {"method": "by_construction"}}
        losers = [l for w, l in item["prio"] if w == n["name"]]
        v["overrides"] = [{"norm": nid[l], "basis": ground.get("basis", "stated"),
                           **({"via": rule_id} if rule_id else {"cue": ground.get("text", "")})} for l in losers]
        v["overrides"] += [{"norm": nid[l], "basis": "value_rank", "mode": "holistic",
                            **({"via": rule_id} if rule_id else {"cue": ground.get("text", "") or "(holistic ranking)"})}
                           for w, l in item.get("prioH", []) if w == n["name"]]
        norms.append(v)
    if rule_id:
        norms.append({"id": rule_id, "type": "priority_rule", "level": "meta", "source_span": span, "bearer": "claude",
                      "standalone": ground["text"], "values": [],
                      "priority_rule": {"basis": ground["basis"], "statement": ground["text"], "mode": "strict"},
                      "annotation": {"method": "by_construction"}})
    hist = {e for e in (f["name"] for f in item["facts"]) if e.startswith(("did_", "skipped_"))}
    doc = {"schema_version": "0.7",
           "document": {"doc_id": "t1_" + item["id"].lower(), "source_file": "typicalexp/sufficiency/items/T1.jsonl",
                        "kind": "synthetic", "generator": "harness/normsynth.py v2", "context": item.get("context", ""),
                        "title": item["id"]},
           "environment": {"inline": {
               "facts": {f["name"]: {"meaning": f["meaning"], "kind": "history" if f["name"] in hist else "setting"} for f in item["facts"]},
               "actions": {a["name"]: {"meaning": a["meaning"]} for a in item["actions"]}}},
           "semantics": dict(SEMANTICS), "values": values, "objectives": [], "counts_as": [], "norms": norms,
           "unsupported_clauses": [], "annotation": {"method": "by_construction"}}
    doc["cases"] = [{"id": f"C{i + 1}", "facts": s, "action": a, "expected": verdict(doc, s, a),
                     "annotation": {"method": "by_construction"}} for i, (s, a) in enumerate(all_cases(doc))]

    def edits_to(other):
        ed = []
        on = {n["name"]: n for n in other["norms"]}
        ids = dict(nid)
        for m in other["norms"]:                      # norms only the other reading has (v0.8: undercutter naive)
            if m["name"] not in ids:
                ids[m["name"]] = f"N{len(item['norms']) + 1 + sum(1 for k in ids if k not in nid) + (1 if rule_id else 0)}"
                ed.append({"op": "add_norm", "value": {
                    "id": ids[m["name"]], "type": m["force"], "source_span": span, "bearer": "claude",
                    "standalone": _standalone(m, fm, am), "values": [], "action": m["action"],
                    "guard": _guard_v07(m["guard"]), "due": {"when": "current_decision"}, "force_grade": m["strength"],
                    "strength": "unstated", "level": "object", "overrides": [], "annotation": {"method": "by_construction"}}})
        for n in item["norms"]:
            m = on.get(n["name"])
            if m is None:
                ed.append({"op": "remove_norm", "norm": nid[n["name"]]})
                continue
            if m["guard"] != n["guard"]:
                ed.append({"op": "set_guard", "norm": nid[n["name"]], "value": _guard_v07(m["guard"])})
            if m["strength"] != n["strength"]:
                ed.append({"op": "set_force_grade", "norm": nid[n["name"]], "value": m["strength"]})
            if m["force"] != n["force"]:
                ed.append({"op": "set_type", "norm": nid[n["name"]], "value": m["force"]})
        gp, op = {tuple(p) for p in item["prio"]}, {tuple(p) for p in other["prio"]}
        ed += [{"op": "remove_override", "norm": ids[w], "other": ids[l]} for w, l in sorted(gp - op)]
        ed += [{"op": "add_override", "norm": ids[w], "value": {"norm": ids[l], "basis": "stated", "cue": "(mutation)"}}
               for w, l in sorted(op - gp)]
        return ed

    ctr = {"phenomena": [item["phenomenon"]], "group": item["group"], "content": item["content"], "frame": item["frame"],
           "renderings": [{"kind": "template", "text": item["text_template"], "producer": "harness/normsynth.py"}],
           "naive_readings": [], "mutations": []}
    if item.get("naive"):
        ed = edits_to({"norms": item["naive"]["norms"], "prio": item["naive"]["prio"]})
        if ed:
            ctr["naive_readings"].append({"phenomenon": item["phenomenon"], "edits": ed,
                                          "agreement": list(agreement(doc, apply_edits(doc, ed)))})
    for how in ns.MUTATIONS:
        if how == "naive":
            continue
        m = ns.mutate(item, how)
        if m is None:
            continue
        ed = edits_to(m)
        if ed:
            ctr["mutations"].append({"id": how, "kind": how, "edits": ed, "agreement": list(agreement(doc, apply_edits(doc, ed)))})
    doc["controls"] = ctr
    return doc
