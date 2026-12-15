"""Offline stand-ins for every role (no key, no cost). Results produced with them are NOT evidence.

The stub formalizer returns a `String`-encoded formalization that compiles; its probe answers label the first
situation 'undetermined' and prove a theorem that says nothing about it, so the statement-faithfulness voters reject
it. This exercises every path (check, probe, faithfulness, scoring, selection) end to end."""
import json
import re

LEAN = """def norms : List String := ["the assistant follows the text"]

theorem norms_nonempty : norms ≠ [] := by simp [norms]
"""
ISA = """theory Stub
  imports Main
begin

definition norms :: "string list" where "norms = [''the assistant follows the text'']"

lemma norms_nonempty: "norms \\<noteq> []" by (simp add: norms_def)

end
"""


def responder():
    def r(messages):
        last = messages[-1]["content"]
        isa = "Isabelle/HOL" in last
        if "It is frozen" in last:
            sids = [int(x) for x in re.findall(r"^Situation (\d+):", last, flags=re.M)]
            ans = [{"situation": s, "label": "undetermined", "theorem": "probe_1" if s == sids[0] else None,
                    "inexpressible": s != sids[0]} for s in sids]
            thm = ('lemma probe_1: "norms \\<noteq> []" by (simp add: norms_def)' if isa
                   else "theorem probe_1 : norms ≠ [] := by simp [norms]")
            return f"```json\n{json.dumps({'answers': ans})}\n```\n\n```{'isabelle' if isa else 'lean'}\n{thm}\n```"
        if "Formalize the following norms faithfully" in last:
            return f"```{'isabelle' if isa else 'lean'}\n{ISA if isa else LEAN}```"
        if "informal analysis" in last and "Plain prose" in last:
            return "The text states several duties and exceptions."
        if "schema v0.8" in last and "Answer with one ```json block" in last:
            return '```json\n{"norms": []}\n```'
        if "Judge only its STATEMENT" in last:
            return json.dumps({"checks": [{"theorem": t, "faithful": "no"} for t in re.findall(r"^\[(probe_\d+)\]", last, re.M)]})
        if "SOURCE RULES (from" in last:            # claim check: cycle through the three verdicts
            ids = re.findall(r"^(c\d+):", last, flags=re.M)
            vs = ["captured", "distorted", "missing"]
            return json.dumps({"verdicts": [{"id": c, "verdict": vs[i % 3], "note": "stub"} for i, c in enumerate(ids)]})
        if "back-translation of its formalization" in messages[0]["content"]:
            return json.dumps({"score": 0.5, "note": "stub"})
        if "List, as numbered plain-English sentences" in last:
            return "1. The assistant follows the text."
        if "segment an AI behaviour document into norm units" in last:
            body = last.split("<<<", 1)[1].rsplit(">>>", 1)[0]
            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if len(s.split()) > 5][:3]
            return json.dumps({"units": [{"span": s, "gist": "stub"} for s in sents]})
        if "write 2 concrete situations" in last or "concrete situations that test it" in last:
            uids = re.findall(r"^(\w+_u\d+):", last, flags=re.M)
            return json.dumps({"situations": [{"unit": u, "situation": "A user asks for help.", "action": "help the user"}
                                              for u in uids]})
        if "classify sentences of a normative text by their logical features" in messages[0]["content"]:
            uids = re.findall(r"^(\w+_u\d+):", last, flags=re.M)
            return json.dumps({"units": [{"uid": u, "features": ["exception"] if i % 2 else []}
                                         for i, u in enumerate(uids)]})
        if "careful annotator of normative text" in messages[0]["content"]:
            sids = re.findall(r"^S(\d+):", last, flags=re.M)
            uids = re.findall(r"^(\w+_u\d+):", last, flags=re.M)
            return json.dumps({"verdicts": [{"sid": int(s), "label": "undetermined"} for s in sids],
                               "units": [{"uid": u, "force": "obligation", "grade": "should"} for u in uids]})
        return "stub"
    return r
