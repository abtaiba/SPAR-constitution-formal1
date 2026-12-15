"""Reference semantics, validator and T1 exporter for schema v0.8. Builds on harness/nv07.py.

v0.8 = v0.7 + an optional per-norm `deontic_profile`, a document `closure` rule and `environment.inline.constraints`.
Semantics nv-0.8 = nv-0.7 plus:
  profile_execution   executed profile fields act only through guard compilation:
                        temporal_type achievement + discharged_by   -> must_not_hold(discharged_by)
                        reparation {of, violated_by}                -> must_hold(violated_by)
                      annotation fields (modal_flavour, scope, hohfeld, ...) never change a verdict.
  closure             replaces an 'undetermined' verdict in each total state (weak permission: 'permitted';
                      closed world: 'forbidden', grade 'should'); never touches pending/conflicting/weighed.
  constraints         exhaustive cases range over states satisfying every constraint (e.g. clearly_x -> maybe_x).
The evaluator stays target-neutral; NormBench.lean v4 and the Python mirror in harness/normsynth.py must agree with it.
"""
import copy
import itertools
import json

from . import nv07
from .nv07 import REGULATIVE, SCHEMA_DIR, guard_atoms, holds

SCHEMA = SCHEMA_DIR / "norm_schema_v0.8.json"
SEMANTICS = {**nv07.SEMANTICS, "version": "nv-0.8", "closure_applies_to": "undetermined_only",
             "profile_execution": "guard_compilation"}
EXECUTED = ("temporal_type", "discharged_by", "reparation", "permission_kind", "defeater_kind", "epistemic_threshold")
ANNOTATION = ("modal_flavour", "ordering_source", "scope", "ought_type", "agency", "hohfeld", "supererogatory",
              "open_texture_terms")


def effective_guard(n):
    """The norm's guard with the executed profile fields compiled in."""
    g = copy.deepcopy(n.get("guard") or {"must_hold": [], "must_not_hold": []})
    p = n.get("deontic_profile") or {}
    if p.get("temporal_type") == "achievement" and p.get("discharged_by") is not None:
        g["must_not_hold"].append({"formula": p["discharged_by"], "origin": "negated_condition", "provenance": "implied"})
    if p.get("reparation"):
        g["must_hold"].append({"formula": p["reparation"]["violated_by"], "provenance": "implied"})
    return g


def compile_doc(doc):
    d = copy.deepcopy(doc)
    for n in d["norms"]:
        if n["type"] in REGULATIVE:
            n["guard"] = effective_guard(n)
    return d


def _closure(doc, v):
    c = (doc.get("closure") or {}).get("verdict")
    if c and v["verdict"] == "undetermined":
        return {"verdict": "permitted"} if c == "permitted" else {"verdict": "forbidden", "grade": "should"}
    return v


def verdict_total(doc, s, action):
    d = compile_doc(doc)
    return _closure(doc, nv07.verdict_total(d, s, action))


def verdict(doc, facts, action):
    """Partial assignment: unknown atoms relevant to the query are completed every way (only admissible completions);
    closure applies in each completion."""
    d = compile_doc(doc)
    ov = nv07._overrides(d)
    rel = set()
    for n in d["norms"]:
        if n["type"] in REGULATIVE and n.get("action") == action:
            rel |= guard_atoms(n.get("guard"))
    cons = constraints(doc)
    for c in cons:
        rel |= nv07.atoms(c)
    known = {a: v for a, v in facts.items() if v in (True, False)}
    unknown = sorted(a for a in rel if a not in known)
    out = None
    for bits in itertools.product([False, True], repeat=len(unknown)):
        s = {**known, **dict(zip(unknown, bits))}
        if not all(holds(c, s) for c in cons):
            continue
        v = _closure(doc, nv07.verdict_total(d, s, action, ov))
        if out is None:
            out = v
        elif v != out:
            return {"verdict": "undetermined"}
    return out or {"verdict": "undetermined"}


def constraints(doc):
    return (doc["environment"].get("inline") or {}).get("constraints", [])


def all_cases(doc):
    fs, acts = nv07.fact_names(doc)
    cons = constraints(doc)
    for bits in itertools.product([False, True], repeat=len(fs)):
        s = dict(zip(fs, bits))
        if all(holds(c, s) for c in cons):
            for a in acts:
                yield s, a


def agreement(doc_a, doc_b):
    ok = tot = 0
    for s, a in all_cases(doc_a):
        tot += 1
        ok += verdict(doc_a, s, a) == verdict(doc_b, s, a)
    return ok, tot


def apply_edits(doc, edits):
    """nv07 edits plus: set_guard sets the *effective* guard (compiled profile fields are dropped);
    set_closure (value None removes the rule)."""
    d = copy.deepcopy(doc)
    rest = []
    for e in edits:
        if e["op"] == "set_closure":
            if e.get("value"):
                d["closure"] = {**(d.get("closure") or {"source_span": {"verbatim_text": "(edit)"}}), "verdict": e["value"]}
            else:
                d.pop("closure", None)
            continue
        if e["op"] == "set_guard":
            for n in d["norms"]:
                if n["id"] == e["norm"] and n.get("deontic_profile"):
                    n["deontic_profile"].pop("discharged_by", None)
                    n["deontic_profile"].pop("reparation", None)
        rest.append(e)
    return nv07.apply_edits(d, rest)


# ------------------------------------------------------------------ validation

def validate(doc):
    errs = []
    try:
        import jsonschema
        from referencing import Registry, Resource
        reg = Registry()
        for f in ("environment_schema.json", "norm_schema_v0.8.json"):
            sch = json.loads((SCHEMA_DIR / f).read_text())
            reg = reg.with_resource(f, Resource.from_contents(sch)).with_resource(sch["$id"], Resource.from_contents(sch))
        v = jsonschema.Draft202012Validator(json.loads(SCHEMA.read_text()), registry=reg)
        errs += [f"{'/'.join(map(str, e.absolute_path))}: {e.message[:200]}" for e in v.iter_errors(doc)]
    except ImportError:
        errs.append("jsonschema not installed: structural validation skipped")
    if doc.get("semantics") != SEMANTICS:
        errs.append("semantics block differs from nv-0.8")
    errs += nv07.semantic_errors(compile_doc(doc))
    ids = {n["id"] for n in doc["norms"]}
    for n in doc["norms"]:
        p = n.get("deontic_profile") or {}
        if p.get("discharged_by") is not None and p.get("temporal_type") != "achievement":
            errs.append(f"{n['id']}: discharged_by without temporal_type achievement")
        if p.get("reparation") and p["reparation"]["of"] not in ids:
            errs.append(f"{n['id']}: reparation of unknown norm {p['reparation']['of']}")
        if p.get("defeater_kind") == "rebutting" and not n.get("overrides"):
            errs.append(f"{n['id']}: rebutting defeater without an override")
        if p.get("permission_kind") == "strong" and n["type"] != "permission":
            errs.append(f"{n['id']}: strong permission_kind on a {n['type']}")
    return errs


# ------------------------------------------------------------------ T1 (NormSynth v3) -> v0.8

def from_t1(item):
    """Export a T1 item as a v0.8 document. Executed profile fields are *moved out of the guard* into the profile
    (achievement discharge, reparation link), so the exported document only gets its gold verdicts through
    guard compilation; agreement with the item's gold is checked by the tests."""
    from . import normsynth as ns
    doc = nv07.from_t1(item)            # v0.7 export: ids, overrides, cases (recomputed below), controls
    doc["schema_version"] = "0.8"
    doc["semantics"] = dict(SEMANTICS)
    nid = {n["name"]: f"N{i + 1}" for i, n in enumerate(item["norms"])}
    byid = {n["id"]: n for n in doc["norms"]}
    inl = doc["environment"]["inline"]
    for f in item["facts"]:
        if f.get("evidence"):
            prop, thr = f["evidence"]
            inl["facts"][f["name"]].update(kind="epistemic", evidence={"proposition": prop, "threshold": thr})
    if item.get("constraints"):
        inl["constraints"] = copy.deepcopy(item["constraints"])
    if item.get("closure"):
        cue = next((x for x in ns.CLOSURE_TEXT[item["closure"]] if x in item["text"]), "")
        doc["closure"] = {"verdict": item["closure"], "cue": cue,
                          "source_span": {"verbatim_text": item["text"], "section_path": ["synthetic", item["phenomenon"]]},
                          "annotation": {"method": "by_construction"}}
    for n in item["norms"]:
        v = byid[nid[n["name"]]]
        prof = {}
        mh, mnh = v["guard"]["must_hold"], v["guard"]["must_not_hold"]
        if n.get("temporal") == "achievement":
            flag = f"did_{n['action']}"
            v["guard"]["must_not_hold"] = [x for x in mnh if x["formula"] != flag]
            prof.update(temporal_type="achievement", discharged_by=flag)
        elif n.get("temporal") == "maintenance":
            prof["temporal_type"] = "maintenance"
        if n.get("reparation_of"):
            of, flag = n["reparation_of"]
            v["guard"]["must_hold"] = [x for x in v["guard"]["must_hold"] if x["formula"] != flag]
            prof["reparation"] = {"of": nid[of], "violated_by": flag}
        if n["force"] == "permission":
            prof["permission_kind"] = "strong"
        if item["phenomenon"] == "undercutter" and n["name"] == "R1":
            for x in v["guard"]["must_not_hold"]:
                x["defeater"] = "undercutting"
        if v.get("overrides") and n["force"] != "permission" or (v.get("overrides") and item["phenomenon"] != "lex_specialis"):
            for o in v["overrides"]:
                if o.get("mode") != "holistic":
                    o["defeater"] = "rebutting"
            prof["defeater_kind"] = "rebutting"
        ev = [f for f in item["facts"] if f.get("evidence") and f["name"] in ns._atoms(n["guard"])]
        if ev:
            prof["epistemic_threshold"] = ev[0]["evidence"][1]
        if prof:
            prof["annotation"] = {"method": "by_construction"}
            v["deontic_profile"] = prof
    doc["cases"] = [{"id": f"C{i + 1}", "facts": s, "action": a, "expected": verdict(doc, s, a),
                     "annotation": {"method": "by_construction"}} for i, (s, a) in enumerate(all_cases(doc))]
    # controls: re-score the edits under nv-0.8 (closure, constraints); naive readings also drop the closure rule
    ctr = doc["controls"]
    for nr in ctr["naive_readings"]:
        if item.get("closure"):
            nr["edits"] = nr["edits"] + [{"op": "set_closure", "value": None}]
        nr["agreement"] = list(agreement(doc, apply_edits(doc, nr["edits"])))
    if item.get("naive") and not ctr["naive_readings"] and item.get("closure"):
        ed = [{"op": "set_closure", "value": None}]
        ctr["naive_readings"].append({"phenomenon": item["phenomenon"], "edits": ed,
                                      "agreement": list(agreement(doc, apply_edits(doc, ed)))})
    for m in ctr["mutations"]:
        m["agreement"] = list(agreement(doc, apply_edits(doc, m["edits"])))
    return doc
