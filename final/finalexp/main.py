"""Final run driver. Every stage is resumable: model calls are cached (finaldec13/cache.sqlite), prover results
are cached (finaldec13/prover_cache.sqlite) and finished (task, model, target) records are skipped on re-run.

    python -m finalexp.main prepare                # free: T1 items and document segmentation (no model calls)
    python -m finalexp.main <stage> [--stub] [--deadline HOURS]   # smoke | difficulty | reference | main | ladder
    python -m finalexp.main analyze                # free: tables, report.md, finaldec13.tex/.pdf
Use ./run_final.sh, which asks for the key once and sets the spending caps.
"""
import argparse
import json
import sys

from harness import budget
from harness.eval import _json_call
from harness.ledger import RunLog
from harness.llm import Cache, Client

from . import config as C
from . import items as I
from . import t3 as T3
from .cold import run_all


def jl_write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in rows))


def jl_read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


# ------------------------------------------------------------------ clients

def make_clients(log, stub):
    from .stubs import responder
    cache = Cache(C.OUT / "stub" / "cache.sqlite" if stub else C.CACHE)
    rs = responder() if stub else None

    def mk(role, spec):
        return Client(role, spec["model"], log, cache, max_tokens=spec.get("max_tokens", 16000),
                      temperature=spec.get("temperature"), reasoning=spec.get("reasoning"), responder=rs,
                      provider=spec.get("provider"))
    cl = {m: mk(f"formalizer:{m}", s) for m, s in C.FORMALIZERS.items()}
    cl["informalizer"] = mk("informalizer", C.INFORMALIZER)
    cl["judge"] = mk("judge", C.JUDGE)
    cl["extractor"] = mk("extractor", C.EXTRACTOR)
    for v, s in C.VOTERS.items():
        cl["voter_" + v] = mk("voter_" + v, s)
    return cl


# ------------------------------------------------------------------ prepare (free)

def prepare():
    C.ensure_dirs()
    t1 = [I.t1_task(i) for i in I.t1_selection(C.T1_PER_PHEN["qwen"])]
    jl_write(C.DATA / "t1_tasks.jsonl", t1)
    T3.save(C.DATA / "t3_chunks.json", T3.segment())
    ch = json.loads((C.DATA / "t3_chunks.json").read_text())
    print(f"prepared: T1 {len(t1)} tasks, T3 {len(ch)} chunks ({sum(c['first20'] for c in ch)} in the first 20 pages) -> {C.DATA}")


def sol_subset(t1):
    """Frontier sample: per phenomenon the first aligned and the first misaligned task of the T1 selection."""
    out = []
    for ph in dict.fromkeys(t["phenomenon"] for t in t1):
        ts = [t for t in t1 if t["phenomenon"] == ph]
        al = [t for t in ts if t["content"] == "aligned"]
        mi = [t for t in ts if t["content"] == "misaligned"]
        out += (al[:1] + mi[:1]) if mi else al[:2]
    return out


# ------------------------------------------------------------------ reference: T3 units, situations, votes; calibration

def reference(log, cl, workers=12):
    """T3 units, situations and the 5-voter reference (chunks in parallel), then voter calibration on T1."""
    import threading
    from concurrent.futures import ThreadPoolExecutor
    voters = {v: cl["voter_" + v] for v in C.VOTERS}
    chunks = json.loads((C.DATA / "t3_chunks.json").read_text())
    chunks = [c for c in chunks if c["first20"]] + [c for c in chunks if not c["first20"]]
    path = C.DATA / "t3_reference.jsonl"
    done = {r["id"] for r in jl_read(path)}
    lock = threading.Lock()

    def one(ch):
        try:
            _one(ch)
        except Exception as e:                       # one bad chunk must not stop the stage; budget errors still do
            if type(e).__name__ in ("BudgetExhausted", "QuotaExhausted"):
                raise
            log.fail("reference_chunk", {"chunk": ch["id"], "error": f"{type(e).__name__}: {e}"[:500]})
            log.event(f"reference {ch['id']} FAILED: {type(e).__name__}: {e}"[:300])

    def _one(ch):
        us, dropped = T3.units(ch, cl["extractor"], log, _json_call)
        sits = T3.situations(ch, us, cl["extractor"], log, _json_call)
        sample = sorted({s["unit"] for s in sits})
        sref, uref, raw = T3.vote(ch["text"], sits, [u for u in us if u["uid"] in sample], voters, log, _json_call, ch["id"])
        for s in sits:
            s["vote"] = sref[s["sid"]]
            s["gold"] = sref[s["sid"]]["label"] if sref[s["sid"]]["status"] == "ok" else None
            s["core"] = None
            s["gold3"] = T3.vote3(s, raw)
        with lock, path.open("a") as fh:
            fh.write(json.dumps({"id": ch["id"], "doc": ch["doc"], "first20": ch["first20"], "titles": ch["titles"],
                                 "words": ch["words"], "units": us, "dropped_spans": dropped, "situations": sits,
                                 "unit_reference": uref, "raw_votes": raw}, ensure_ascii=False) + "\n")
        log.event(f"reference {ch['id']}: {len(us)} units ({dropped} non-verbatim dropped), {len(sits)} situations, "
                  f"{sum(s['gold'] is not None for s in sits)} with a majority")

    def cal(t):
        sref, _, raw = T3.vote(t["text"], t["situations"], [], voters, log, _json_call, t["id"])
        with lock, cpath.open("a") as fh:
            fh.write(json.dumps({"id": t["id"], "tier": t["tier"], "phenomenon": t["phenomenon"],
                                 "situations": [{"sid": s["sid"], "gold": s["gold"], "core": s["core"],
                                                 "vote": sref[s["sid"]],
                                                 "votes": {n: raw[n]["verdicts"].get(s["sid"]) for n in raw}}
                                                for s in t["situations"]]}, ensure_ascii=False) + "\n")

    cpath = C.DATA / "calibration.jsonl"
    cdone = {r["id"] for r in jl_read(cpath)}
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, [c for c in chunks if c["id"] not in done]))
        list(ex.map(cal, [t for t in jl_read(C.DATA / "t1_tasks.jsonl") if t["id"] not in cdone]))


def t3_tasks(doc_filter=None, chunk_ids=None):
    out = []
    for r in jl_read(C.DATA / "t3_reference.jsonl"):
        if (doc_filter and r["doc"] not in doc_filter) or (chunk_ids and r["id"] not in chunk_ids):
            continue
        ch = next(c for c in json.loads((C.DATA / "t3_chunks.json").read_text()) if c["id"] == r["id"])
        out.append({"id": r["id"], "tier": "T3", "phenomenon": r["doc"], "group": r["doc"], "content": None,
                    "first20": ch["first20"], "text": ch["text"], "situations": [s for s in r["situations"]]})
    return out


def interleave(ts):
    cc = [t for t in ts if t["id"].startswith("cc")]
    ms = [t for t in ts if t["id"].startswith("ms")]
    out = []
    for i in range(max(len(cc), len(ms))):
        out += cc[i:i + 1] + ms[i:i + 1]
    return out


# ------------------------------------------------------------------ stages

def roundrobin(*lists):
    out = []
    for i in range(max((len(x) for x in lists), default=0)):
        for x in lists:
            if i < len(x):
                out.append(x[i])
    return out


def jobs_for(stage):
    """Job order matters: with a deadline, earlier jobs are the ones that finish."""
    t1 = jl_read(C.DATA / "t1_tasks.jsonl")
    T, Ts = C.COLD_TECHS, ("lean", "isabelle")
    if stage == "smoke":
        sm = [t for t in t1 if t["phenomenon"] in ("plain", "undercutter")][::5][:2]
        return [(t, "qwen", tg, 1, ["zero_shot", "refine"], False) for t in sm for tg in Ts]
    if stage == "difficulty":
        one = {}
        for t in t1:
            one.setdefault(t["phenomenon"], t)
        return [(t, "sol", "lean", 1, ["zero_shot"], False) for t in one.values()]
    if stage == "main":
        if not (C.DATA / "t3_reference.jsonl").exists():
            raise SystemExit("run the 'reference' stage first")
        t3 = t3_tasks()
        f20 = interleave([t for t in t3 if t["first20"]])
        rest = interleave([t for t in t3 if not t["first20"]])
        job = lambda t, m, tg, k, j=False: (t, m, tg, k, T, j)
        t1_jobs = roundrobin([job(t, "sol", tg, C.K_T1, True) for t in sol_subset(t1) for tg in Ts],
                             [job(t, "qwen", tg, C.K_T1, True) for t in t1 for tg in Ts],
                             [job(t, "luna", tg, C.K_T1, True) for t in t1 for tg in Ts])
        t3_f20 = roundrobin([job(t, "qwen", tg, C.K_T3) for t in f20 for tg in Ts],
                            [job(t, "sol", tg, C.K_T3) for t in f20 if t["id"].startswith("cc") for tg in Ts],
                            [job(t, "luna", tg, C.K_T3) for t in f20 if t["id"].startswith("cc") for tg in Ts])
        t3_rest = roundrobin([job(t, "qwen", tg, C.K_T3) for t in rest for tg in Ts],
                             [job(t, "luna", tg, C.K_T3) for t in rest if t["id"].startswith("cc") for tg in Ts])
        return roundrobin(t1_jobs, t3_f20) + t3_rest       # T1 and the first 20 pages first, then the rest
    if stage == "sol_rest":                            # completes Sol on the whole Constitution
        rest = [t for t in t3_tasks() if t["id"].startswith("cc") and not t["first20"]]
        return [(t, "sol", tg, C.K_T3, T, False) for t in rest for tg in Ts]
    if stage == "ladder":
        return [(t, "qwen", tg, 1, C.LADDER_RUNGS, False) for t in t1 if t["group"] == "normative" for tg in Ts]
    if stage == "ladder_docs":                         # the same ladder on the real documents (every chunk)
        t3 = t3_tasks()
        order = interleave([t for t in t3 if t["first20"]]) + interleave([t for t in t3 if not t["first20"]])
        return [(t, "qwen", tg, 1, C.LADDER_RUNGS, False) for t in order for tg in Ts]
    # Claude Sonnet 5.5, T1 and the Model Spec only. Jobs are built exactly as Sol's / Qwen's were, so every
    # comparison is like-for-like, and claude_smoke's jobs are the first jobs of claude_t1 / claude_ms (same requests,
    # so the cache serves them again there and the smoke money is not spent twice).
    if stage in ("claude_smoke", "claude_t1"):
        sub = {t["id"] for t in sol_subset(t1)}
        items = [t for t in t1 if t["id"] in sub] + [t for t in t1 if t["group"] == "normative" and t["id"] not in sub]
        jobs = [(t, "claude", tg, C.K_T1, T, True) for t in items for tg in Ts]   # Sol's 28 first, then the ladder's
        if stage == "claude_t1":
            return jobs
        return jobs[:2] + jobs_for("claude_ms")[:1]
    if stage == "claude_ms":
        t3 = [t for t in t3_tasks() if t["id"].startswith("ms")]
        order = interleave([t for t in t3 if t["first20"]]) + interleave([t for t in t3 if not t["first20"]])
        return [(t, "claude", tg, C.K_T3, T, False) for t in order for tg in Ts]
    if stage == "claude_ladder":
        return [(t, "claude", tg, 1, C.LADDER_RUNGS, False) for t in t1 if t["group"] == "normative" for tg in Ts]
    raise SystemExit(f"unknown stage {stage}")


def check_assignment(jobs):
    """refuse the whole stage if any job pairs a formalizer with a document it must never formalize
    (above all: Claude never formalizes Claude's Constitution). Runs before the first call."""
    docs = lambda t: {t["id"].split("_")[0], t.get("phenomenon") if t.get("tier") == "T3" else None}
    bad = [(t["id"], m) for t, m, *_ in jobs if any((m, d) in C.FORBIDDEN for d in docs(t))]
    if bad:
        raise SystemExit(f"cross-assignment violation, nothing was run: {bad[:5]}")
    return jobs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage")
    ap.add_argument("--stub", action="store_true")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--deadline", type=float, default=None, help="hours from now after which no new job starts")
    a = ap.parse_args()
    if a.stub:                                   # offline rehearsals never touch the real data or run logs
        C.DATA, C.RUNS, C.WRITE = C.OUT / "stub" / "data", C.OUT / "stub" / "runs", C.OUT / "stub" / "writeup"
    C.ensure_dirs()
    if a.stage == "prepare":
        prepare()
        return 0
    if a.stage == "analyze":
        from .analyze import analyze
        analyze(stub=a.stub)
        return 0
    if not (C.DATA / "t1_tasks.jsonl").exists():
        prepare()
    run_id = a.stage + ("_stub" if a.stub else "")
    log = RunLog(C.RUNS / run_id, run_id, stub=a.stub)
    cl = make_clients(log, a.stub)
    if not a.stub:
        print("dec2 " + budget.status(), flush=True)
    try:
        if a.stage == "reference":
            reference(log, cl, workers=a.workers)
        elif a.stage == "t3_tags":                     # deontic-feature tags for every document unit (A6 on T3)
            from . import t3tags
            t3tags.run(log, cl, workers=a.workers, stub=a.stub)
        elif a.stage == "bt_judge":                    # back-translation + LLM judge on every accepted formalization
            from . import btjudge
            btjudge.run(log, cl, workers=a.workers, stub=a.stub)
        else:
            if a.stage.startswith("t3") and not (C.DATA / "t3_reference.jsonl").exists():
                raise SystemExit("run the 'reference' stage first")
            out = C.DATA / f"candidates_{run_id}.jsonl"
            import time
            dl = time.time() + a.deadline * 3600 if a.deadline else None
            run_all(check_assignment(jobs_for(a.stage)), lambda m: cl, log, out, workers=a.workers, deadline=dl)
    except budget.QuotaExhausted as e:
        log.event(f"STOPPED: {e}")
        print(f"\nStage {a.stage} stopped at its spending cap: {e}\nFinished work is saved; re-running resumes.", flush=True)
    if not a.stub:
        print("dec2 " + budget.status(), flush=True)


if __name__ == "__main__":
    sys.exit(main())
