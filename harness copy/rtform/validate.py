"""Validate a single extracted annotation (norm or counts-as) against schema v0.6 and the fixed vocabulary."""
import json
from functools import lru_cache

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from . import paths
from .env import args_of, load_env, name_of, record_atoms
from check_environment import ATOM, norm  # noqa: E402


@lru_cache(maxsize=None)
def _validator(defname):
    schemas = {n: json.loads((d / n).read_text()) for d, n in ((paths.V6, "norm_schema_v0.6.json"), (paths.SCHEMAS, "environment_schema.json"))}
    reg = Registry().with_resources(
        [(s["$id"], Resource.from_contents(s)) for s in schemas.values()]
        + [(n, Resource.from_contents(s)) for n, s in schemas.items()])
    return Draft202012Validator({"$ref": f"norm_schema_v0.6.json#/$defs/{defname}"}, registry=reg)


def schema_errors(rec, defname="Norm"):
    return [f"{'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message[:200]}" for e in _validator(defname).iter_errors(rec)]


def symbol_errors(rec, env=None):
    env = env or load_env()
    facts, actions = record_atoms(rec)
    out = []
    ca = rec.get("counts_as")
    if isinstance(ca, dict) and "status_fact" in ca:  # a symbol name, not an atom: check the name, not the arity
        facts.remove(ca["status_fact"])
        if ca["status_fact"] not in env["facts"]:
            out.append(f"fact '{ca['status_fact']}' is not in the vocabulary (use an existing symbol or mark the clause unsupported)")
    for a, table, what, key in [(x, env["facts"], "fact", "args") for x in facts] + [(x, env["actions"], "action", "params") for x in actions]:
        if not isinstance(a, str) or not ATOM.match(a):
            out.append(f"malformed {what} atom {a!r}")
            continue
        n = name_of(a)
        if n not in table:
            out.append(f"{what} '{n}' is not in the vocabulary (use an existing symbol or mark the clause unsupported)")
            continue
        if len(args_of(a)) != len(table[n][key]):
            out.append(f"{what} {a} should have {len(table[n][key])} argument(s) ({', '.join(table[n][key])})")
        out += [f"constant '{x}' in {a} is not declared" for x in args_of(a) if x[:1].islower() and x not in env["constants"]]
    if "bearer" in rec and rec["bearer"] not in env["constants"]:
        out.append(f"bearer '{rec['bearer']}' is not a declared constant")
    return out


def span_error(rec, sources):
    sp = rec.get("source_span")
    if not sp:
        return []
    full = sources.get(rec.get("_doc"), ("",))[0]
    return [] if norm(sp["verbatim_text"]) in full else [f"verbatim_text is not a verbatim substring of the source"]


def validate(rec, kind="norm", env=None):
    defname = {"norm": "Norm", "counts_as": "CountsAs", "unsupported": "UnsupportedClause"}[kind]
    clean = {k: v for k, v in rec.items() if not k.startswith("_")}
    errs = schema_errors(clean, defname)
    if kind != "unsupported":
        try:
            errs += symbol_errors(clean, env)
        except Exception as e:  # malformed formulas
            errs.append(f"could not read formulas: {e}")
    return errs
