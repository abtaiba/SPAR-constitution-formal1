"""OpenRouter chat client with lossless logging.

Differences from an earlier version:
  * every HTTP attempt (including retries and failures) is recorded, with the full error body;
  * the full response JSON is kept (text, reasoning, finish_reason, usage incl. cost, serving provider);
  * nothing is truncated; prompts/responses go to content-addressed blobs;
  * the cache key includes `sample_idx`, so best-of-k samples are k distinct calls, and the cache stores the full
    response JSON so a cache hit reproduces the record exactly (marked cached=True);
  * `temperature` is sent only if the model's OpenRouter listing supports it (Anthropic models there do not), and
    the decision is recorded in each request.
"""
import hashlib
import json
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from . import budget
from .keys import KEY_ENV
from .ledger import now

URL = "https://openrouter.ai/api/v1"
_MODEL_INFO = None
_INFO_LOCK = threading.Lock()


from .budget import QuotaExhausted  # noqa: E402  (defined in budget.py; BudgetExhausted subclasses it)


def model_info():
    """{model_id: listing} from the public OpenRouter catalogue (no key needed), fetched once per process."""
    global _MODEL_INFO
    with _INFO_LOCK:
        if _MODEL_INFO is None:
            with urllib.request.urlopen(f"{URL}/models", timeout=60) as r:
                _MODEL_INFO = {m["id"]: m for m in json.load(r)["data"]}
    return _MODEL_INFO


class Cache:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.execute("create table if not exists r (k text primary key, v text, t real)")
        self.lock = threading.Lock()

    @staticmethod
    def key(*parts):
        return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()

    def get(self, k):
        with self.lock:
            row = self.db.execute("select v from r where k=?", (k,)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, k, v):
        with self.lock:
            self.db.execute("insert or replace into r values (?,?,?)", (k, json.dumps(v), time.time()))
            self.db.commit()


class Client:
    """One model in one role. `call()` returns (text, record); the record is already written to the run log."""

    def __init__(self, role, model, log, cache=None, max_tokens=16000, temperature=None, reasoning=None,
                 retries=5, timeout=900, responder=None, provider=None):
        self.role, self.model, self.log, self.cache = role, model, log, cache
        self.provider = provider          # OpenRouter provider routing, e.g. {"ignore": ["cloudflare"]}
        self.max_tokens, self.temperature, self.reasoning = max_tokens, temperature, reasoning
        self.retries, self.timeout, self.responder = retries, timeout, responder

    # ------------------------------------------------------------ request body
    def body(self, messages, json_mode=False):
        b = {"model": self.model, "messages": messages, "max_tokens": self.max_tokens, "usage": {"include": True}}
        notes = {}
        if self.temperature is not None:
            supported = True
            if self.responder is None:
                supported = "temperature" in model_info().get(self.model, {}).get("supported_parameters", [])
            if supported:
                b["temperature"] = self.temperature
            notes["temperature_sent"] = supported
        if self.reasoning:
            b["reasoning"] = self.reasoning
        if self.provider:
            b["provider"] = self.provider
        if json_mode:
            b["response_format"] = {"type": "json_object"}
        return b, notes

    # ------------------------------------------------------------ call
    def call(self, messages, *, sample_idx=0, round_idx=0, tag="", json_mode=False, meta=None):
        body, notes = self.body(messages, json_mode)
        ck = Cache.key(self.model, messages, {k: v for k, v in body.items() if k not in ("messages",)}, sample_idx)
        rec = {"call_id": uuid.uuid4().hex, "ts": now(), "role": self.role, "model": self.model, "tag": tag,
               "sample_idx": sample_idx, "round_idx": round_idx, "meta": meta or {},
               "request": {"messages_blob": self.log.blobs.put(messages),
                           "params": {k: v for k, v in body.items() if k != "messages"}, **notes},
               "cache_key": ck, "attempts": []}
        hit = self.cache.get(ck) if self.cache else None
        if hit is not None:
            rec["cached"] = True
            resp, rec["attempts"] = hit["response"], hit.get("attempts", [])
        else:
            rec["cached"] = False
            if self.responder is None:  # real call: hard spending cap (harness/budget.py)
                resp = None
                held = budget.reserve(self.model, len(json.dumps(messages)), self.max_tokens)
                try:
                    resp = self._post(body, rec)
                finally:
                    cost = None
                    try:
                        cost = (resp.get("usage") or {}).get("cost")
                    except Exception:
                        pass
                    budget.settle(held, cost, self.model, self.role, getattr(self.log, "run_id", None))
            else:
                resp = self._post(body, rec)
        text = self._finish(rec, resp)
        if self.cache and rec["status"] in ("ok", "truncated", "empty", "refusal"):
            # failed HTTP calls are not cached, so a re-run retries them
            self.cache.put(ck, {"response": resp, "attempts": rec["attempts"]})
        self.log.llm.append(rec)
        if rec["status"] != "ok":
            self.log.fail("llm_call", {"role": self.role, "model": self.model, "tag": tag, "status": rec["status"],
                                       "call_id": rec["call_id"], "sample_idx": sample_idx, "round_idx": round_idx,
                                       "finish_reason": rec.get("finish_reason"), "attempts": rec["attempts"],
                                       "response_blob": rec.get("response_blob")})
        return text, rec

    def _post(self, body, rec):
        if self.responder is not None:  # test double
            t0 = time.time()
            text = self.responder(body["messages"])
            rec["attempts"].append({"try": 0, "ts": now(), "http_status": 200, "latency_s": time.time() - t0})
            return {"choices": [{"message": {"content": text}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "cost": 0.0}, "provider": "stub"}
        key = os.environ.get(KEY_ENV)
        if not key:
            raise RuntimeError(f"{KEY_ENV} is not set; run through harness.run, which asks for it")
        data = json.dumps(body).encode()
        for attempt in range(self.retries):
            t0 = time.time()
            a = {"try": attempt, "ts": now()}
            req = urllib.request.Request(f"{URL}/chat/completions", data=data, method="POST",
                                         headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                                  "X-Title": "dec2-autoformalization"})
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    raw = r.read().decode(errors="replace")
                a.update(http_status=200, latency_s=time.time() - t0)
                d = json.loads(raw)
                if "error" in d and not d.get("choices"):
                    a.update(error_blob=self.log.blobs.put(raw), error="provider error in 200 body")
                    rec["attempts"].append(a)
                    if attempt == self.retries - 1:
                        return {"error": d["error"], "_raw_blob": a["error_blob"]}
                else:
                    rec["attempts"].append(a)
                    return d
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="replace")
                a.update(http_status=e.code, latency_s=time.time() - t0, error_blob=self.log.blobs.put(msg))
                rec["attempts"].append(a)
                if e.code == 402:
                    raise QuotaExhausted(msg[:500]) from None
                if e.code in (400, 401, 403, 404) or attempt == self.retries - 1:
                    return {"error": {"code": e.code, "message": msg}, "_raw_blob": a["error_blob"]}
            except Exception as e:  # timeouts, connection resets
                a.update(http_status=None, latency_s=time.time() - t0, error=f"{type(e).__name__}: {e}")
                rec["attempts"].append(a)
                if attempt == self.retries - 1:
                    return {"error": {"code": None, "message": f"{type(e).__name__}: {e}"}}
            time.sleep(min(120, 2 ** attempt * 4))

    def _finish(self, rec, resp):
        rec["response_blob"] = self.log.blobs.put(resp)
        if "error" in resp and not resp.get("choices"):
            rec.update(status="api_error", text_blob=None, error=resp["error"])
            return ""
        ch = resp["choices"][0]
        msg = ch.get("message", {})
        text = msg.get("content") or ""
        reasoning = msg.get("reasoning") or ""
        u = resp.get("usage") or {}
        rec.update(text_blob=self.log.blobs.put(text), reasoning_blob=self.log.blobs.put(reasoning) if reasoning else None,
                   finish_reason=ch.get("finish_reason"), native_finish_reason=ch.get("native_finish_reason"),
                   provider=resp.get("provider"), response_id=resp.get("id"),
                   usage={"prompt_tokens": u.get("prompt_tokens"), "completion_tokens": u.get("completion_tokens"),
                          "reasoning_tokens": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                          "cost": u.get("cost")},
                   text_chars=len(text))
        if ch.get("finish_reason") == "length":
            rec["status"] = "truncated"
        elif not text.strip():
            rec["status"] = "empty"
        else:
            rec["status"] = "ok"
        return text


def make_clients(cfg_roles, log, cache, responders=None):
    """cfg_roles: {role: {model, max_tokens, temperature, reasoning}} -> {role: Client}."""
    out = {}
    for role, m in cfg_roles.items():
        out[role] = Client(role, m["model"], log, cache, max_tokens=m.get("max_tokens", 16000),
                           temperature=m.get("temperature"), reasoning=m.get("reasoning"),
                           responder=(responders or {}).get(role))
    return out
