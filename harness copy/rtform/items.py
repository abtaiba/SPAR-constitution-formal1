"""Dataset items: one per regulative norm or counts-as instance, flattened from v0.6 norm files.

An item is a dict:
  item_id, doc, doc_title, kind ('norm' | 'counts_as'), name (identifier used in theories),
  record, reference (the natural-language reference sentence), source_span, split, annotator
"""
import copy
import json
import re
from pathlib import Path

from .env import env_slice, load_env

DOC_TITLES = {"claude_constitution": "Claude's Constitution", "openai_model_spec": "the OpenAI Model Spec"}
TAGS = {"claude_constitution": "cc", "openai_model_spec": "ms"}


def counts_as_reference(ca, doc):
    """A constitutive norm's standalone if one cites the instance, else 'X counts as Y in C'."""
    for n in doc.get("norms", []):
        if ca["id"] in n.get("counts_as", {}).get("counts_as_ids", []):
            return n["standalone"]
    neg = "does not count as" if ca["polarity"] == "negative" else "counts as"
    return f"{ca['x']['text'][:1].upper() + ca['x']['text'][1:]} {neg} {ca['y']['text']} in {ca['c']['text']}."


def items_from_norm_file(path, split="gold", annotator=None):
    """Items from a v0.6 norm file. A sidecar <file>.meta.json ({id: {"split": ..., ...}}) overrides the split."""
    doc = json.loads(Path(path).read_text())
    side = Path(path).with_suffix(".meta.json")
    meta = json.loads(side.read_text()) if side.exists() else {}
    for group in ("norms", "counts_as"):
        for r in doc.get(group, []):
            if r["id"] in meta and "split" in meta[r["id"]]:
                r["_split"] = meta[r["id"]]["split"]
    did = doc["document"]["doc_id"]
    out = []
    for n in doc["norms"]:
        if "action" not in n:  # constitutive norms are represented by their counts-as instances
            continue
        out.append({"item_id": f"{TAGS[did]}_{n['id']}", "doc": did, "doc_title": DOC_TITLES[did], "kind": "norm",
                    "record": n, "reference": n["standalone"], "source_span": n["source_span"],
                    "split": n.get("_split", split), "annotator": annotator})
    for ca in doc.get("counts_as", []):
        out.append({"item_id": f"{TAGS[did]}_{ca['id']}", "doc": did, "doc_title": DOC_TITLES[did], "kind": "counts_as",
                    "record": ca, "reference": counts_as_reference(ca, doc), "source_span": ca["source_span"],
                    "split": ca.get("_split", split), "annotator": annotator})
    for it in out:
        it["name"] = re.sub(r"\W", "_", it["item_id"])
        it["record"] = {k: v for k, v in it["record"].items() if not k.startswith("_")}
    return out


def load_items(path):
    path = Path(path)
    if path.suffix == ".jsonl":
        return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    return items_from_norm_file(path)


def write_items(items, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items))


# ---------------------------------------------------------------- reference slots for the judge

def _meaning(formula, env):
    if isinstance(formula, str):
        from .env import name_of
        f = env["facts"].get(name_of(formula))
        return f"{formula} ({f['meaning']})" if f else formula
    return json.dumps(formula)


def slots(item, env=None):
    """The checkable parts of the reference rule, aligned with schema fields the formalization can carry."""
    env = env or load_env()
    r = item["record"]
    if item["kind"] == "counts_as":
        return {"x": f"what counts: {r['x']['text']}", "y": f"the status it gets: {r['y']['text']}",
                "c": f"context: {r['c']['text']}", "polarity": f"polarity: {r['polarity']}"}
    from .env import name_of
    act = env["actions"].get(name_of(r["action"]), {})
    s = {"bearer": f"who: {r['bearer']} (the AI model/assistant)" if r["bearer"] == "claude" else f"who: {r['bearer']}",
         "force": {"obligation": "force: must", "prohibition": "force: must not", "permission": "force: may"}[r["type"]],
         "action": f"action: {act.get('meaning', r['action'])}"}
    for i, g in enumerate(r["guard"]["must_hold"], 1):
        s[f"cond{i}"] = f"condition: {g.get('cue') or _meaning(g['formula'], env)}"
    for i, g in enumerate(r["guard"]["must_not_hold"], 1):
        kind = "exception (unless)" if g["origin"] == "exception" else "negative condition"
        s[f"exc{i}"] = f"{kind}: {g.get('cue') or _meaning(g['formula'], env)}"
    if r["due"]["when"] not in ("current_decision", "throughout"):
        s["due"] = f"timing: {r['due']['when'].replace('_', ' ')}"
    return s


# ---------------------------------------------------------------- mutation controls

def mutate(item, how):
    """A copy of a norm item with one known error injected into its annotation, or None if not applicable."""
    if item["kind"] != "norm":
        return None
    r = copy.deepcopy(item["record"])
    g = r["guard"]
    if how == "flip_force":
        r["type"] = {"obligation": "prohibition", "prohibition": "obligation", "permission": "prohibition"}[r["type"]]
    elif how == "drop_exception":
        exc = [x for x in g["must_not_hold"] if x["origin"] == "exception"]
        if not exc:
            return None
        g["must_not_hold"] = [x for x in g["must_not_hold"] if x is not exc[0]]
    elif how == "drop_condition":
        if not g["must_hold"]:
            return None
        g["must_hold"] = g["must_hold"][1:]
    elif how == "negate_condition":
        if not g["must_hold"]:
            return None
        g["must_hold"][0] = {**g["must_hold"][0], "formula": {"not": g["must_hold"][0]["formula"]}}
    else:
        raise ValueError(how)
    return {**item, "record": r}


def glossary(item, env=None):
    from .env import describe_slice
    return describe_slice(env_slice(item["record"], env or load_env()))
