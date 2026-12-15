"""Role/family separation (rule, Revision 2):

  family(formalizer) == family(claim_lister)            (one family does formalization, S2 DB and claim lists)
  formalizer model != claim_lister model                 (the claim lister is a weaker sibling)
  family(informalizer), family(judge), family(formalizer) pairwise distinct
"""
from pathlib import Path

import yaml

CFG = Path(__file__).resolve().parent / "config" / "models.yaml"
REQUIRED = ("formalizer", "claim_lister", "informalizer", "judge")


class RoleViolation(ValueError):
    pass


def load(path=CFG):
    return yaml.safe_load(Path(path).read_text())


def family(model, fams):
    for name, prefixes in fams.items():
        if any(model.startswith(p) for p in prefixes):
            return name
    raise RoleViolation(f"model {model!r} belongs to no declared family")


def validate(pipeline, fams):
    missing = [r for r in REQUIRED if r not in pipeline]
    if missing:
        raise RoleViolation(f"missing roles: {missing}")
    f = {r: family(pipeline[r]["model"], fams) for r in REQUIRED}
    if f["formalizer"] != f["claim_lister"]:
        raise RoleViolation(f"claim lister must be the formalizer's family: {f}")
    if pipeline["formalizer"]["model"] == pipeline["claim_lister"]["model"]:
        raise RoleViolation("claim lister must be a different (weaker) model than the formalizer")
    trio = [f["formalizer"], f["informalizer"], f["judge"]]
    if len(set(trio)) != 3:
        raise RoleViolation(f"formalizer / informalizer / judge families must be pairwise distinct: {f}")
    return f


def get(name, path=CFG):
    cfg = load(path)
    p = {k: v for k, v in cfg["pipelines"][name].items() if k != "documents"}
    validate(p, cfg["families"])
    return p


def documents(name, path=CFG):
    return load(path)["pipelines"][name].get("documents", ["cc", "ms"])


LAB = {"cc": "anthropic", "ms": "openai"}


def check_cross(cfg=None):
    """No pipeline formalizes (or lists claims for) its own lab's document; auxiliary families are used nowhere else."""
    cfg = cfg or load()
    fams = cfg["families"]
    used = set()
    for name, p in cfg["pipelines"].items():
        f = family(p["formalizer"]["model"], fams)
        used |= {family(p[r]["model"], fams) for r in REQUIRED}
        for d in p.get("documents", ["cc", "ms"]):
            if LAB[d] == f:
                raise RoleViolation(f"{name}: {f} would formalize its own lab's document {d}")
    for role, m in (cfg.get("auxiliary") or {}).items():
        if family(m["model"], fams) in used:
            raise RoleViolation(f"auxiliary {role} ({m['model']}) shares a family with a pipeline role")
    return True


def auxiliary(role, path=CFG):
    return load(path)["auxiliary"][role]


if __name__ == "__main__":
    cfg = load()
    for n, p in cfg["pipelines"].items():
        print(n, validate({k: v for k, v in p.items() if k != "documents"}, cfg["families"]), "documents:", p.get("documents"))
    print("cross-assignment ok:", check_cross(cfg))
