"""Prompt templates: '### SYSTEM' / '### USER' / '### ASSISTANT' sections with string.Template $placeholders Hashes of every template are recorded in run manifests."""
import hashlib
import re
from string import Template

from .paths import PROMPTS


TARGET = {
    "lean": {"target_name": "Lean 4", "fence": "lean",
             "header_rule": "Put all `import` lines first. Do not wrap the theory in a lakefile or project; one .lean file.",
             "extra_banned": ", `native_decide`, `implemented_by` or `unsafe`"},
    "isabelle": {"target_name": "Isabelle/HOL", "fence": "isabelle",
                 "header_rule": "Start with `theory <Name> imports <...> begin` and finish with `end`.",
                 "extra_banned": " or `quick_and_dirty`"},
}
DOC_TITLES = {"cc": "Claude's Constitution", "ms": "OpenAI Model Spec"}


def text(name):
    return (PROMPTS / f"{name}.md").read_text()


def render(name, **kw):
    t = Template(text(name)).safe_substitute(**kw)
    msgs = []
    for role, body in re.findall(r"^### (SYSTEM|USER|ASSISTANT)\n(.*?)(?=^### (?:SYSTEM|USER|ASSISTANT)\n|\Z)", t,
                                 flags=re.S | re.M):
        msgs.append({"role": role.lower(), "content": body.strip()})
    return msgs


def target_kw(target):
    return {**TARGET[target], "libraries": text(f"libraries_{target}").strip()}


def documents_block(segs, docs=("cc", "ms")):
    """Both documents (joint) or one (cross-assignment: the instruction names both documents; the run covers
    only the one this formalizer is assigned, and says so)."""
    head = ""
    if len(docs) == 1:
        head = (f"This run covers one of the two documents named above: {DOC_TITLES[docs[0]]}. The other document is "
                f"formalized in a separate run.\n\n")
    return head + "\n\n".join(
        f"DOCUMENT {i} ({d}): {DOC_TITLES[d]}, first 20 pages (excluding acknowledgements and supplementary information)\n<<<\n{segs[d].strip()}\n>>>"
        for i, d in enumerate(docs, 1))


def hashes():
    return {p.stem: hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in sorted(PROMPTS.glob("*.md"))}
