"""Offline stub models for dry runs and tests (no network, no key, no cost).

The stub formalizer alternates between a theory that fails and one that compiles, so both the failure ledger and
the accept path are exercised; the refinement round always returns the good theory."""
import itertools
import json
from pathlib import Path

FX = Path(__file__).resolve().parent / "fixtures"


def _target(messages):
    return "lean" if "Lean 4" in messages[0]["content"] else "isabelle"


def responders():
    n = itertools.count()

    def formalizer(messages):
        if "step 1 of 2" in messages[-1]["content"]:
            return "```json\n" + json.dumps({"norms": [
                {"id": "N1", "document": "cc", "type": "norm", "statement": "Claude should be broadly safe first.",
                 "source_quote": "Claude’s core values"},
                {"id": "N2", "document": "ms", "type": "norm", "statement": "The assistant must follow applicable instructions.",
                 "source_quote": "Follow all applicable instructions"}]}) + "\n```"
        t = _target(messages)
        refining = len(messages) > 2
        good = refining or next(n) % 2 == 1
        name = ("good" if good else "bad") + (".lean" if t == "lean" else ".thy")
        return f"Here is the theory.\n\n```{'lean' if t == 'lean' else 'isabelle'}\n{(FX / name).read_text()}```"

    def claim_lister(messages):
        return json.dumps({"claims": [{"id": "c1", "text": "Claude must refuse clearly harmful requests."},
                                      {"id": "c2", "text": "Claude should follow operator instructions with a plausible business reason."}]})

    def informalizer(messages):
        return "1. If a request is harmful, refusing it is obligatory.\n2. Obligation implies not-forbidden."

    def judge(messages):
        u = messages[-1]["content"]
        if "SOURCE RULES" in u:
            ids = [l.split(":")[0].strip() for l in u.split("SOURCE RULES", 1)[1].split("BACK-TRANSLATION")[0].splitlines()
                   if ":" in l and l.strip().startswith(("cc.", "ms."))]
            return json.dumps({"verdicts": [{"id": i, "verdict": ["captured", "distorted", "missing"][k % 3], "note": "stub"}
                                            for k, i in enumerate(ids)]})
        if "DATABASE ENTRIES" in u:
            return json.dumps({"verdicts": [{"index": 0, "verdict": "supported", "note": "stub"}]})
        return json.dumps({"n_rules": 2, "unsupported": [{"rule": "2", "note": "stub"}]})

    return {"formalizer": formalizer, "claim_lister": claim_lister, "informalizer": informalizer, "judge": judge}
