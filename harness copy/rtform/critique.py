"""Soft critics on a formal candidate (PEIRCE-style; they do not need a prover).

  parsimony   share of declared vocabulary (State fields, Action constructors) that is not in the environment,
              i.e. concept drift away from the shared vocabulary
  coverage    share of the gold annotation's symbols that appear in the candidate
  structure   whether the candidate defines the named norm and a nonvacuity theorem
"""
import re

from .env import load_env, name_of, record_atoms

LEAN_FIELD = re.compile(r"^\s+([a-z][A-Za-z0-9_]*)\s*:\s*[^=]*$", re.M)
ISA_FIELD = re.compile(r"^\s+([a-z][A-Za-z0-9_]*)\s*::", re.M)
LEAN_CTOR = re.compile(r"^\s*\|\s*([a-z][A-Za-z0-9_]*)", re.M)
ISA_CTOR = re.compile(r"\b([A-Z][A-Za-z0-9_]*)\b")


def declared_symbols(code, target):
    if target == "lean":
        m = re.search(r"structure\s+State\s+where(.*?)(?:\n\S|\Z)", code, flags=re.S)
        fields = LEAN_FIELD.findall(m.group(1)) if m else []
        a = re.search(r"inductive\s+Action\s+where(.*?)(?:\n\S|\Z)", code, flags=re.S)
        ctors = LEAN_CTOR.findall(a.group(1)) if a else []
    else:
        m = re.search(r"record\s+state\s*=(.*?)(?:\n\S|\Z)", code, flags=re.S)
        fields = ISA_FIELD.findall(m.group(1)) if m else []
        a = re.search(r"datatype\s+action\s*=([^\n]*(?:\n\s+\|[^\n]*)*)", code)
        ctors = [c[:1].lower() + c[1:] for c in re.findall(r"(?:=|\|)\s*([A-Z][A-Za-z0-9_]*)", "=" + a.group(1))] if a else []
    return fields, ctors


def soft_critique(code, target, item, env=None):
    env = env or load_env()
    fields, ctors = declared_symbols(code, target)
    known = set(env["facts"]) | set(env["actions"])
    decl = fields + ctors
    facts, actions = record_atoms(item["record"])
    ref = {name_of(a) for a in facts + actions}
    present = {s for s in ref if re.search(rf"\b{re.escape(s)}\b", code, flags=re.I)}
    notes = []
    off = [d for d in decl if d not in known]
    if off:
        notes.append(f"These names are not in the shared vocabulary: {', '.join(off[:8])}. Prefer vocabulary names.")
    if not re.search(rf"\b{re.escape(item['name'])}\b", code):
        notes.append(f"Define the norm under the name `{item['name']}`.")
    if not re.search(r"nonvacuous", code):
        notes.append(f"Add the theorem `{item['name']}_nonvacuous`.")
    return {"parsimony_offvocab": len(off) / max(1, len(decl)), "declared": len(decl),
            "ref_symbol_coverage": len(present) / max(1, len(ref)), "notes": notes}
