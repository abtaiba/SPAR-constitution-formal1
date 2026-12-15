"""t3_tags stage: tag every norm-bearing sentence (unit) of the two documents with the deontic features it shows, so
that the A6 comparison (monotone vs non-monotone phenomena) can be made on the real documents and not only on T1.

Three voters from different families (config.TAGGERS) tag each chunk's units independently; a feature counts when at
least two of the three say so. A unit is 'normative' when it shows at least one non-monotone feature (NONMONOTONE),
and 'reference' otherwise (a plain or merely conditional norm). No formalizer is involved.

Output: finaldec13/data/t3_tags.jsonl, one row per chunk: {id, units: {uid: {features, group, votes}}}. Resumable.
"""
import json
import threading
from concurrent.futures import ThreadPoolExecutor

from harness.eval import _json_call

from . import config as C

FEATURES = {
    "conditional": "applies only when a stated condition holds",
    "exception": "has an exception ('unless', 'except', 'this does not apply when'), stated in the sentence or elsewhere "
                 "in the passage",
    "priority": "is ranked against other norms, values or principals, explicitly or through an ordering stated elsewhere",
    "violation_response": "says what to do after a norm has been broken or something has gone wrong (repair, "
                          "contrary-to-duty)",
    "graded_force": "has hedged or graded force ('generally', 'by default', 'usually', 'prefer', 'should' as advice "
                    "rather than requirement)",
    "ongoing": "must be maintained throughout an interaction rather than done once",
    "adjustable_default": "is a default that operators or users can switch on or off",
    "undercutter": "names a consideration that removes the reason for a norm without contradicting it",
    "epistemic": "depends on beliefs, evidence or likelihoods ('if there is a reasonable chance', 'if Claude believes')",
    "holistic_judgment": "asks for weighing considerations or using judgment rather than following a fixed rule",
}
NONMONOTONE = [f for f in FEATURES if f != "conditional"]


def tag_msgs(chunk_text, units):
    feats = "\n".join(f"- {k}: {v}" for k, v in FEATURES.items())
    ul = "\n".join(f"{u['uid']}: {u['span']}" for u in units)
    return [{"role": "system", "content": "You classify sentences of a normative text by their logical features. "
                                          "JSON only."},
            {"role": "user", "content":
             f"PASSAGE:\n<<<\n{chunk_text}\n>>>\n\nFor each numbered sentence below (taken verbatim from the passage), "
             f"list which of these features it has, reading it in the context of the passage:\n{feats}\n\n"
             f"SENTENCES:\n{ul}\n\nAnswer JSON: {{\"units\": [{{\"uid\": \"...\", \"features\": [\"...\"]}}]}}. "
             f"A sentence with none of the features gets an empty list."}]


def run(log, cl, workers=12, stub=False):
    path = C.DATA / "t3_tags.jsonl"
    done = {json.loads(x)["id"] for x in path.read_text().splitlines() if x.strip()} if path.exists() else set()
    refs = [json.loads(x) for x in (C.DATA / "t3_reference.jsonl").read_text().splitlines() if x.strip()]
    texts = {c["id"]: c["text"] for c in json.loads((C.DATA / "t3_chunks.json").read_text())}
    lock = threading.Lock()

    def one(r):
        try:
            units = r["units"]
            if not units:
                return
            votes = {}
            for v in C.TAGGERS:
                d, _ = _json_call(cl["voter_" + v], log, tag_msgs(texts[r["id"]], units), f"tags|{r['id']}|{v}",
                                  {"stage": "t3_tags", "chunk": r["id"], "voter": v})
                votes[v] = {u.get("uid"): [f for f in (u.get("features") or []) if f in FEATURES]
                            for u in ((d or {}).get("units") or []) if isinstance(u, dict)}
            out = {}
            for u in units:
                per = {v: votes[v].get(u["uid"]) for v in C.TAGGERS}
                answered = [x for x in per.values() if x is not None]
                feats = [f for f in FEATURES if sum(f in x for x in answered) >= 2] if len(answered) >= 2 else None
                group = None if feats is None else ("normative" if any(f in NONMONOTONE for f in feats) else "reference")
                out[u["uid"]] = {"features": feats, "group": group, "votes": per}
            with lock, path.open("a") as fh:
                fh.write(json.dumps({"id": r["id"], "units": out}, ensure_ascii=False) + "\n")
            log.event(f"t3_tags {r['id']}: {len(units)} units, "
                      f"{sum(o['group'] == 'normative' for o in out.values())} normative")
        except Exception as e:                       # one bad chunk must not stop the stage; budget errors still do
            if type(e).__name__ in ("BudgetExhausted", "QuotaExhausted"):
                raise
            log.fail("t3_tags_chunk", {"chunk": r["id"], "error": f"{type(e).__name__}: {e}"[:500]})

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, [r for r in refs if r["id"] not in done]))
