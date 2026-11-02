"""JSON Schemas that constrain model answers (structured outputs), built from a document's own vocabulary.

The annotation schema is a flat, non-recursive object per unit: every symbol is chosen from the vocabulary's
enums, every argument from its constants or a variable letter, and every sentence id from the chunk. Fields that
do not apply to a unit's kind are null. rtform.dataset.compact turns an answer into a full v0.6 annotation, which is
then validated against the v0.6 JSON Schema (that check covers what an enum cannot, e.g. each symbol's arity).
"""

REGULATIVE = ["obligation", "prohibition", "permission"]
CONSTITUTIVE = ["definition", "role_assignment", "status_assignment", "power_conferral", "classification"]
DUE = ["current_decision", "next_decision", "before_action", "after_action", "every_response", "throughout"]
NEEDS_ANCHOR = {"before_action", "after_action"}
STRENGTH = ["absolute", "explicitly_overridable", "implicitly_overridable", "presumptive"]
REASONS = ["vague_threshold", "judgment_dependent", "not_action_guiding", "about_document_author", "needs_degrees",
           "needs_richer_time", "outside_vocabulary", "rare_case"]
VARIABLES = ["A", "B", "C", "I", "J", "K", "X", "Y", "Z"]
LABELS = ["N", "C", "V", "U", "X"]


def nullable(schema):
    return {"anyOf": [schema, {"type": "null"}]}


def obj(props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def answer_schema(env, sids, lead_sids=()):
    """Schema for {"units": [...], "skip": [...]} over `env`'s symbols; `sids` are the chunk's sentence ids and
    `lead_sids` further ids (from context) a list item may name as its lead-in."""
    args = {"type": "array", "items": {"type": "string", "enum": sorted(env["constants"]) + VARIABLES}}
    sid = {"type": "string", "enum": list(sids)}
    defs = {
        "fact_atom": obj({"symbol": {"type": "string", "enum": sorted(env["facts"])}, "args": args}),
        "action_atom": obj({"symbol": {"type": "string", "enum": sorted(env["actions"])}, "args": args}),
        "literal": obj({"symbol": {"type": "string", "enum": sorted(env["facts"])}, "args": args,
                        "negated": {"type": "boolean"}}),
    }
    defs["condition"] = obj({"any_of": {"type": "array", "items": {"$ref": "#/$defs/literal"}, "minItems": 1}})
    s_or_null = lambda enum: nullable({"type": "string", "enum": enum})  # noqa: E731
    unit = obj({
        "s": {"type": "array", "items": sid, "minItems": 1},
        "lead": s_or_null(list(sids) + [x for x in lead_sids if x not in sids]),
        "kind": {"type": "string", "enum": ["norm", "constitutive", "unsupported"]},
        "type": s_or_null(REGULATIVE + CONSTITUTIVE),
        "standalone": nullable({"type": "string"}),
        "action": nullable({"$ref": "#/$defs/action_atom"}),
        "if": {"type": "array", "items": {"$ref": "#/$defs/condition"}},
        "unless": {"type": "array", "items": {"$ref": "#/$defs/condition"}},
        "due": s_or_null(DUE),
        "due_anchor": nullable({"$ref": "#/$defs/action_atom"}),
        "strength": s_or_null(STRENGTH),
        "overridable_by": {"type": "array", "items": {"type": "string", "enum": sorted(env["constants"])}},
        "modal": nullable({"type": "string"}),
        "x": nullable({"type": "string"}),
        "x_kind": s_or_null(["entity", "act", "content", "state"]),
        "x_formula": nullable({"$ref": "#/$defs/condition"}),
        "y": nullable({"$ref": "#/$defs/fact_atom"}),
        "y_kind": s_or_null(["role", "status", "act_type", "authority_level", "category"]),
        "c": nullable({"type": "string"}),
        "polarity": s_or_null(["positive", "negative"]),
        "reason": s_or_null(REASONS),
        "note": nullable({"type": "string"}),
    })
    defs["unit"] = unit
    return {**obj({"units": {"type": "array", "items": {"$ref": "#/$defs/unit"}},
                   "skip": {"type": "array", "items": sid}}), "$defs": defs}


def record_schema(env):
    """Schema for one norm unit written by the formalizer in the `schema` condition (no sentence ids)."""
    full = answer_schema(env, ["clause"])
    unit = {k: v for k, v in full["$defs"]["unit"].items()}
    unit["properties"] = {k: v for k, v in unit["properties"].items() if k not in ("s", "lead")}
    unit["required"] = [k for k in unit["required"] if k not in ("s", "lead")]
    return {**unit, "$defs": {k: v for k, v in full["$defs"].items() if k != "unit"}}


def triage_schema(sids):
    return obj({"labels": obj({s: {"type": "string", "enum": LABELS} for s in sids})})
