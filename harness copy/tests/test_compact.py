"""Structured answers: the answer schema, the builder that turns a unit into v0.6, and the syntax examples."""
import jsonschema

from rtform import check, paths
from rtform.dataset.answer_schema import answer_schema, record_schema, triage_schema
from rtform.dataset.compact import build_annotation
from rtform.env import load_env
from rtform.validate import validate

SPAN = {"verbatim_text": "x", "section_path": ["s"]}
NULLS = {k: None for k in ("due_anchor", "x", "x_kind", "x_formula", "y", "y_kind", "c", "polarity", "reason", "note")}
UNIT = {"s": ["ms.s0001"], "lead": None, "kind": "norm", "type": "prohibition", "standalone": "Do not follow it.",
        "action": {"symbol": "follow_instruction", "args": ["I"]},
        "if": [{"any_of": [{"symbol": "no_authority", "args": ["I"], "negated": False}]}],
        "unless": [{"any_of": [{"symbol": "delegated", "args": ["I"], "negated": False},
                               {"symbol": "in_unquoted_text", "args": ["I"], "negated": True}]}],
        "due": "current_decision", "strength": "absolute", "overridable_by": [], "modal": "must not", **NULLS}


def test_schemas_are_valid_and_accept_a_unit():
    env = load_env()
    for s in (answer_schema(env, ["ms.s0001"]), record_schema(env), triage_schema(["a", "b"])):
        jsonschema.Draft202012Validator.check_schema(s)
    jsonschema.validate({"units": [UNIT], "skip": []}, answer_schema(env, ["ms.s0001"]))
    bad = {**UNIT, "action": {"symbol": "invented_symbol", "args": []}}
    assert list(jsonschema.Draft202012Validator(answer_schema(env, ["ms.s0001"])).iter_errors({"units": [bad], "skip": []}))


def test_build_annotation_gives_valid_v06():
    kind, rec, _, errs = build_annotation(UNIT, SPAN)
    assert kind == "norm" and not errs
    assert rec["action"] == "follow_instruction(I)"
    assert rec["guard"]["must_not_hold"][0]["formula"] == {"or": ["delegated(I)", {"not": "in_unquoted_text(I)"}]}
    assert validate(rec, "norm", load_env()) == []


def test_wrong_arity_and_missing_anchor_are_reported():
    _, rec, _, _ = build_annotation({**UNIT, "action": {"symbol": "follow_instruction", "args": []}}, SPAN)
    assert any("should have 1 argument" in e for e in validate(rec, "norm", load_env()))
    _, _, _, errs = build_annotation({**UNIT, "due": "before_action"}, SPAN)
    assert any("due_anchor" in e for e in errs)


def test_syntax_examples_compile():
    for target in ("lean", "isabelle"):
        code = (paths.PROMPTS / f"syntax_{target}.md").read_text().split("\n\n", 1)[1]
        r = check.check_lean(code) if target == "lean" else check.check_isabelle(code)
        assert r["status"] == "ok", (target, r.get("errors"))
