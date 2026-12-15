"""bt_judge stage: back-translation + LLM-as-judge on EVERY accepted formalization, T1 and both documents.

The standard autoformalization faithfulness check: back-translate the formal code into English (informalizer: phi-4),
then ask an LLM judge (Gemini Flash) how exactly the back-translation states the same norms as the source text (0..1).
During the formalization stages this ran only on T1 pool samples (judge=True on T1 jobs). This stage runs it on every
accepted candidate (every technique) of every formalization stage, including the two documents, so the judge's verdict
can be compared with what the formalization actually proves (gold on T1, the voted reference on the documents).

Claim check:
the same judge marks every rule of the source as captured / distorted / missing in the back-translation. Rules = for
T1, the item's norm sentences (one per generated norm or priority; the 'Context:' sentence is not a rule); for the
documents, the verbatim normative units extracted for the voted reference (t3_reference.jsonl; chunks with no unit get
no claim check). Neither the rule list nor the judge ever sees a formalization, only the back-translation.

Requests are byte-identical to the ones the formalization stages sent (cold.bt_msgs / cold.judge_msgs), so everything
already back-translated or judged is served from the cache at no cost. Candidates whose code is identical (e.g. 'bok'
is often the same file as pool sample 's0') are judged once. No formalizer is called. Resumable: rows already in
data/bt_judge.jsonl are skipped.
"""
import hashlib
import json
import threading
from concurrent.futures import ThreadPoolExecutor

import re

from harness import prompts as P
from harness.eval import _json_call

from . import config as C
from .cold import bt_msgs, f1, judge_msgs

SOURCES = ["main", "sol_rest", "claude_t1", "claude_ms"]   # formalization stages whose candidates are judged


def _jl(p):
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def texts():
    """{task id: source text} for T1 items and T3 chunks."""
    out = {t["id"]: t["text"] for t in _jl(C.DATA / "t1_tasks.jsonl")}
    ch = C.DATA / "t3_chunks.json"
    if ch.exists():
        out.update({c["id"]: c["text"] for c in json.loads(ch.read_text())})
    return out


def claims():
    """{task id: [{id, text}]}: the rules each source states (see module docstring)."""
    out = {}
    for t in _jl(C.DATA / "t1_tasks.jsonl"):
        body = re.sub(r"^Context:[^.]*\.\s*", "", t["text"].strip())
        sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", body) if x.strip()]
        out[t["id"]] = [{"id": f"c{i + 1}", "text": x} for i, x in enumerate(sents)]
    for r in _jl(C.DATA / "t3_reference.jsonl"):
        out[r["id"]] = [{"id": f"c{i + 1}", "text": u["span"]} for i, u in enumerate(r.get("units") or [])]
    return out


def claim_check(cl, log, task, doc, rules, bt, meta):
    """[{id, verdict, note}] for every rule; 'unscored' if the judge skipped it."""
    if not rules:
        return None
    title = {"T1": "synthetic norm item", "cc": "Claude's Constitution", "ms": "OpenAI Model Spec"}[doc]
    listing = "\n".join(f"{c['id']}: {c['text']}" for c in rules)
    msgs = P.render("score", doc_title=title, title=task, claims=listing, backtranslation=bt)
    d, _ = _json_call(cl["judge"], log, msgs, f"claims|{meta['task']}|{meta['model']}|{meta['target']}", meta)
    got = {v.get("id"): v for v in (d or {}).get("verdicts", []) if isinstance(v, dict)}
    ok = {"captured", "distorted", "missing"}
    return [{"id": c["id"], "verdict": (got.get(c["id"]) or {}).get("verdict") if (got.get(c["id"]) or {}).get("verdict") in ok
             else "unscored", "note": (got.get(c["id"]) or {}).get("note")} for c in rules]


def jobs(stub=False):
    """One job per (stage, uid, code): the accepted candidates sharing that code are listed in 'cids'."""
    sfx = "_stub" if stub else ""
    out = {}
    for st in SOURCES:
        for r in _jl(C.DATA / f"candidates_{st}{sfx}.jsonl"):
            for c in r["candidates"]:
                if not c.get("accepted") or not (c.get("code") or "").strip():
                    continue
                sha = hashlib.sha256(c["code"].encode()).hexdigest()[:16]
                k = (st, r["uid"], sha)
                if k not in out:
                    out[k] = {"stage": st, "uid": r["uid"], "task": r["task"], "tier": r["tier"],
                              "doc": "T1" if r["tier"] == "T1" else r["task"][:2], "model": r["model"],
                              "target": r["target"], "code_sha": sha, "code": c["code"], "cids": []}
                out[k]["cids"].append(c["cid"])
    return list(out.values())


def run(log, cl, workers=8, stub=False):
    out_p = C.DATA / f"bt_judge{'_stub' if stub else ''}.jsonl"
    done = {(r["stage"], r["uid"], r["code_sha"]) for r in _jl(out_p)}
    src, rules = texts(), claims()
    todo = [j for j in jobs(stub) if (j["stage"], j["uid"], j["code_sha"]) not in done]
    log.event(f"bt_judge: {len(todo)} formalizations to judge ({len(done)} already done)")
    lock = threading.Lock()

    def one(j):
        text = src.get(j["task"])
        if text is None:
            log.fail("bt_judge", {"uid": j["uid"], "error": "source text not found"})
            return
        meta = {"task": j["task"], "model": j["model"], "target": j["target"]}
        try:
            bt, rec = cl["informalizer"].call(bt_msgs(j["target"], j["code"]), tag=f"backtranslate|{j['uid']}", meta=meta)
            if not (bt or "").strip():
                row = {"judge": None, "status": f"no back-translation ({rec.get('status')})"}
            else:
                d, jrec = _json_call(cl["judge"], log, judge_msgs(text, bt), f"judge|{j['uid']}", meta)
                try:
                    sc = float((d or {}).get("score"))
                    sc = sc if 0.0 <= sc <= 1.0 else None
                except (TypeError, ValueError):
                    sc = None
                row = {"judge": sc, "note": (d or {}).get("note"), "status": "ok" if sc is not None else "judge unparsable",
                       "bt_blob": log.blobs.put(bt), "cycle_f1": f1(text, bt), "bt_truncated": rec.get("status") == "truncated"}
                cv = claim_check(cl, log, j["task"], j["doc"], rules.get(j["task"]), bt, meta)
                if cv is not None:
                    n = {k: sum(v["verdict"] == k for v in cv) for k in ("captured", "distorted", "missing", "unscored")}
                    row |= {"claims_n": len(cv), **{f"claims_{k}": n[k] for k in n}, "claims_blob": log.blobs.put(cv)}
        except Exception as e:  # noqa: BLE001
            log.fail("bt_judge", {"uid": j["uid"], "error": f"{type(e).__name__}: {e}"})
            if type(e).__name__ in ("BudgetExhausted", "QuotaExhausted"):
                raise
            return
        rec_out = {k: v for k, v in j.items() if k != "code"} | row
        with lock, out_p.open("a") as fh:
            fh.write(json.dumps(rec_out, ensure_ascii=False, default=str) + "\n")

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))
    log.event(f"bt_judge: done; {len(_jl(out_p))} rows in {out_p.name}")
