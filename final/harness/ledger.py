"""Lossless, append-only records.

Every run directory holds:
  blobs/<sha256>          content-addressed payloads (prompts, raw responses, reasoning, code, prover output)
  llm_calls.jsonl         one record per model call, with every retry
  attempts.jsonl          one record per formalization attempt (best-of-k sample or refinement round)
  prover.jsonl            one record per prover check
  eval.jsonl              back-translation / claims / scoring records
  failures.jsonl          every non-ok attempt or call (pointers into blobs); also mirrored to the global ledger
Nothing is truncated, overwritten or deleted. Strings pass through keys.scrub() before being written.
"""
import datetime
import hashlib
import json
import threading
from pathlib import Path

from .keys import scrub
from .paths import DEC2, GLOBAL_FAILURES

_LOCK = threading.Lock()


def now():
    return datetime.datetime.now().isoformat(timespec="milliseconds")


class Blobs:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, text):
        if text is None:
            return None
        if not isinstance(text, str):
            text = json.dumps(text, ensure_ascii=False, indent=1)
        text = scrub(text)
        h = hashlib.sha256(text.encode()).hexdigest()
        p = self.root / h
        if not p.exists():
            p.write_text(text)
        return h

    def get(self, h):
        return (self.root / h).read_text() if h else None


class Jsonl:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, rec):
        line = scrub(json.dumps(rec, ensure_ascii=False, default=str))
        with _LOCK, self.path.open("a") as f:
            f.write(line + "\n")

    def read(self):
        if not self.path.exists():
            return []
        return [json.loads(x) for x in self.path.read_text().splitlines() if x.strip()]


class RunLog:
    def __init__(self, run_dir, run_id, stub=False):
        self.dir, self.run_id = Path(run_dir), run_id
        self.dir.mkdir(parents=True, exist_ok=True)
        self.blobs = Blobs(self.dir / "blobs")
        self.llm = Jsonl(self.dir / "llm_calls.jsonl")
        self.attempts = Jsonl(self.dir / "attempts.jsonl")
        self.prover = Jsonl(self.dir / "prover.jsonl")
        self.eval = Jsonl(self.dir / "eval.jsonl")
        self.failures = Jsonl(self.dir / "failures.jsonl")
        # stub (offline dry-run) failures never enter the real ledger
        self.global_failures = Jsonl(GLOBAL_FAILURES.with_name("failures_stub.jsonl") if stub else GLOBAL_FAILURES)
        self.events = Jsonl(self.dir / "events.jsonl")

    def fail(self, kind, rec):
        """Record a failure in the run ledger and the global ledger, with the blob directory to resolve pointers."""
        r = {"ts": now(), "run_id": self.run_id, "kind": kind,
             "blob_dir": str((self.dir / "blobs").relative_to(DEC2)), **rec}
        self.failures.append(r)
        self.global_failures.append(r)

    def event(self, msg, **kw):
        self.events.append({"ts": now(), "msg": msg, **kw})
        print(f"[{self.run_id}] {msg}", flush=True)
