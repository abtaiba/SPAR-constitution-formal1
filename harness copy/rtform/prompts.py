"""Prompt templates (prompts/*.md): '### SYSTEM' / '### USER' sections with $placeholders."""
import json
import re
from string import Template

from . import paths

TARGET = {"lean": {"target_name": "Lean 4", "fence": "lean", "import_note": " and do not write `import` lines"},
          "isabelle": {"target_name": "Isabelle/HOL", "fence": "isabelle",
                       "import_note": "; start with `theory Item imports NormLogic.NormLogic begin` and end with `end`"}}


def load(template):
    return (paths.PROMPTS / f"{template}.md").read_text()


def render(template, **kw):
    """Fill a template and split it into chat messages."""
    text = Template(load(template)).safe_substitute(**kw)
    parts = re.split(r"^### (SYSTEM|USER)\s*$", text, flags=re.M)
    msgs = []
    for role, body in zip(parts[1::2], parts[2::2]):
        msgs.append({"role": role.lower(), "content": body.strip()})
    return msgs


def fill(template, **kw):
    return Template(load(template)).safe_substitute(**kw)


def prelude(target):
    return (paths.PRELUDE / ("NormLogic.lean" if target == "lean" else "NormLogic.thy")).read_text().strip()


def extract_json(text):
    """The first JSON value in a ```json block, or the first {...} / [...] in the text."""
    m = re.search(r"```(?:json)?\s*\n(.*?)```", text, flags=re.S)
    cands = [m.group(1)] if m else []
    for o, c in (("{", "}"), ("[", "]")):
        i, j = text.find(o), text.rfind(c)
        if i != -1 and j > i:
            cands.append(text[i:j + 1])
    for c in cands:
        try:
            return json.loads(c)
        except Exception:
            continue
    return None
