"""The shared environment: loading it, the slice an item uses, and a vocabulary listing for prompts."""
import json
from functools import lru_cache

from . import paths
from check_environment import ATOM, atoms_of  # noqa: E402  (schemas/tools, put on sys.path by paths)


@lru_cache(maxsize=None)
def load_env(path=None):
    return json.loads((path or paths.ENV_FILE).read_text())


def name_of(atom):
    return ATOM.match(atom).group(1)


def args_of(atom):
    return [x for x in (ATOM.match(atom).group(2) or "").split(",") if x]


def record_atoms(rec):
    """Fact atoms and action atoms an annotation mentions (norm, counts-as instance or anything with formulas)."""
    facts, actions = [], []
    if "action" in rec:
        actions.append(rec["action"])
    for g in rec.get("guard", {}).get("must_hold", []) + rec.get("guard", {}).get("must_not_hold", []):
        facts += atoms_of(g["formula"])
    if "x" in rec:  # counts-as
        facts += atoms_of(rec["x"]["formula"]) + [rec["y"]["atom"]] + atoms_of(rec["c"].get("formula", True))
    if "counts_as" in rec and isinstance(rec["counts_as"], dict) and "status_fact" in rec["counts_as"]:
        facts.append(rec["counts_as"]["status_fact"])
    return facts, actions


def closure(env, fact_names):
    """Fact names plus everything their unfoldings mention, recursively."""
    seen, todo = set(), list(fact_names)
    while todo:
        n = todo.pop()
        if n in seen or n not in env["facts"]:
            continue
        seen.add(n)
        u = env["facts"][n].get("unfolding")
        if u:
            todo += [name_of(a) for a in atoms_of(u["grounds"])]
    return seen


def env_slice(rec, env=None, unfold=True):
    """The facts, actions and constants an annotation uses, with their meanings."""
    env = env or load_env()
    facts, actions = record_atoms(rec)
    fnames = {name_of(a) for a in facts}
    if unfold:
        fnames = closure(env, fnames)
    anames = {name_of(a) for a in actions}
    consts = {x for a in facts + actions for x in args_of(a) if x[:1].islower()}
    return {
        "facts": {n: env["facts"][n] for n in sorted(fnames) if n in env["facts"]},
        "actions": {n: env["actions"][n] for n in sorted(anames) if n in env["actions"]},
        "constants": {c: env["constants"][c] for c in sorted(consts) if c in env["constants"]},
    }


def describe_slice(sl):
    """Plain-text glossary of a slice, used as context for formalizers and back-translators."""
    out = []
    for n, f in sl["facts"].items():
        out.append(f"fact {n}({', '.join(f['args'])}): {f['meaning']}")
    for n, a in sl["actions"].items():
        out.append(f"action {n}({', '.join(a['params'])}): {a['meaning']}")
    for c, v in sl["constants"].items():
        out.append(f"constant {c} : {v['sort']} - {v['meaning']}")
    return "\n".join(out)


def vocabulary_text(env=None, doc=None):
    """The whole vocabulary as a compact listing (for extraction prompts); optionally only symbols used by doc."""
    env = env or load_env()
    keep = (lambda e: doc is None or doc in e.get("docs", [doc]))
    sig = lambda n, ps: f"{n}({', '.join(ps)})" if ps else n  # noqa: E731  zero-argument symbols are written bare
    lines = ["SORTS (types of arguments, not facts): " + ", ".join(env["sorts"]),
             "CONSTANTS (write the name only, e.g. op):",
             *[f"  {c} — {v['sort']}: {v['meaning']}" for c, v in env["constants"].items()],
             "FACTS (name and the sort of each argument):"]
    lines += [f"  {sig(n, f['args'])} [{f['kind']}] {f['meaning']}" for n, f in env["facts"].items() if keep(f)]
    lines.append("ACTIONS:")
    lines += [f"  {sig(n, a['params'])} [{a['kind']}] {a['meaning']}" for n, a in env["actions"].items() if keep(a)]
    return "\n".join(lines)
