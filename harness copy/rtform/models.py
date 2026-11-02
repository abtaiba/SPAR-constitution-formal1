"""Model providers behind one batched interface, with an on-disk response cache.

Every provider implements generate(prompts) -> list[str], where each prompt is a list of chat messages
[{"role": "system"|"user"|"assistant", "content": str}]. Providers:

  stub      deterministic test double (a Python callable)
  hf        transformers, one GPU, sequential (works anywhere, slow)
  vllm      vLLM offline batching (fast on Colab L4/A100)
  openai    OpenAI API; key from OPENAI_API_KEY or the Colab secret of that name (optional, not used by default)
  colab_ai  google.colab.ai: Gemini models built into Colab, no API key. It must run inside the notebook
            kernel (call rtform from Python, not through a !shell subprocess)

Open-weight models such as openai/gpt-oss-20b run through hf or vllm. Their reasoning channel is stripped
from the output. No API keys are needed by default; any that are configured are read from the environment or
Colab secrets and never written to logs, caches or manifests.
"""
import gc
import hashlib
import json
import os
import sqlite3
import threading
import time
from pathlib import Path


def colab_secret(name):
    try:
        from google.colab import userdata  # type: ignore
        return userdata.get(name)
    except Exception:
        return None


def secret(name):
    return os.environ.get(name) or colab_secret(name)


def strip_reasoning(text):
    """Keep only the final answer of reasoning models (gpt-oss 'harmony' channels, <think> blocks)."""
    for marker in ("<|channel|>final<|message|>", "assistantfinal"):
        if marker in text:
            text = text.rsplit(marker, 1)[1]
    if "</think>" in text:
        text = text.rsplit("</think>", 1)[1]
    return text.replace("<|return|>", "").replace("<|end|>", "").strip()


class Cache:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.execute("create table if not exists r (k text primary key, v text, t real)")
        self.lock = threading.Lock()

    @staticmethod
    def key(model_key, messages, params):
        return hashlib.sha256(json.dumps([model_key, messages, params], sort_keys=True).encode()).hexdigest()

    def get(self, k):
        row = self.db.execute("select v from r where k=?", (k,)).fetchone()
        return row[0] if row else None

    def put(self, k, v):
        with self.lock:
            self.db.execute("insert or replace into r values (?,?,?)", (k, v, time.time()))
            self.db.commit()


class LLM:
    provider = "base"

    def __init__(self, model, max_new_tokens=1024, temperature=0.0, cache=None, progress=False, **kw):
        self.model, self.max_new_tokens, self.temperature, self.kw = model, max_new_tokens, temperature, kw
        self.cache, self.progress = cache, progress
        self.usage = {"calls": 0, "cached": 0, "prompt_chars": 0, "output_chars": 0}

    @property
    def key(self):
        return f"{self.provider}:{self.model}"

    def params(self, **over):
        p = {"max_new_tokens": over.get("max_new_tokens", self.max_new_tokens),
             "temperature": over.get("temperature", self.temperature)}
        if over.get("schema"):  # JSON Schema the answer must follow (structured outputs, where the provider has them)
            p["schema"] = over["schema"]
        return p

    def generate(self, prompts, schemas=None, **over):
        """schemas: optional list with one JSON Schema (or None) per prompt; `schema=` applies one to all."""
        plist = [self.params(**{**over, "schema": s}) for s in schemas] if schemas else [self.params(**over)] * len(prompts)
        params = plist[0] if plist else self.params(**over)
        out, todo = [None] * len(prompts), []
        for i, m in enumerate(prompts):
            k = Cache.key(self.key, m, plist[i])
            hit = self.cache.get(k) if self.cache else None
            if hit is not None:
                out[i] = hit
                self.usage["cached"] += 1
            else:
                todo.append((i, k))
        if todo:
            first = {}  # identical prompts in one batch are generated once
            for i, k in todo:
                first.setdefault(k, i)
            uniq = list(first.items())
            fresh, t0, step = {}, time.time(), max(1, len(uniq) // 10)
            # each response is cached as soon as it arrives, so an interrupted run keeps its finished calls
            stream = (self._threaded([prompts[i] for _, i in uniq], [plist[i] for _, i in uniq])
                      if schemas and hasattr(self, "_one") else self._stream([prompts[i] for _, i in uniq], params))
            for j, text in stream:
                k, i = uniq[j]
                fresh[k] = text
                self.usage["calls"] += 1
                self.usage["prompt_chars"] += sum(len(x["content"]) for x in prompts[i])
                self.usage["output_chars"] += len(text)
                if text.startswith("<<error"):
                    self.usage["errors"] = self.usage.get("errors", 0) + 1
                elif self.cache:  # failed calls are not cached, so a re-run retries them
                    self.cache.put(k, text)
                if self.progress and len(uniq) > 1 and (len(fresh) % step == 0 or len(fresh) == len(uniq)):
                    el = time.time() - t0
                    print(f"  {self.model}: {len(fresh)}/{len(uniq)} calls, {el / 60:.1f} min, "
                          f"~{el / len(fresh) * (len(uniq) - len(fresh)) / 60:.1f} min left, "
                          f"{self.usage.get('errors', 0)} errors", flush=True)
            for i, k in todo:
                out[i] = fresh[k]
        return out

    def _stream(self, prompts, params):
        """Yield (index, text) as responses complete. Threaded providers override this to yield out of order."""
        yield from enumerate(self._generate(prompts, params))

    def _threaded(self, prompts, params):
        from concurrent.futures import ThreadPoolExecutor, as_completed
        ex = ThreadPoolExecutor(self.workers)
        try:
            per = params if isinstance(params, list) else [params] * len(prompts)  # one params dict per prompt
            futs = {ex.submit(self._one, m, p): j for j, (m, p) in enumerate(zip(prompts, per))}
            for f in as_completed(futs):
                yield futs[f], f.result()  # QuotaExhausted propagates and stops the run
        finally:
            ex.shutdown(wait=True, cancel_futures=True)

    def _generate(self, prompts, params):
        raise NotImplementedError

    def release(self):
        """Free GPU memory so the next model can load (one model at a time on small Colab GPUs)."""
        gc.collect()
        try:
            import torch
            torch.cuda.empty_cache()
        except Exception:
            pass


class StubLLM(LLM):
    provider = "stub"

    def __init__(self, model="stub", responder=None, **kw):
        super().__init__(model, **kw)
        self.responder = responder or (lambda messages: "")

    def _generate(self, prompts, params):
        return [self.responder(m) for m in prompts]


class HFLLM(LLM):
    provider = "hf"

    def __init__(self, model, load_in_4bit=False, dtype="auto", batch_size=4, chat_template_kwargs=None, **kw):
        super().__init__(model, **kw)
        self.chat_template_kwargs = chat_template_kwargs or {}  # e.g. {"reasoning_effort": "low"} for gpt-oss
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(model, token=secret("HF_TOKEN"))
        self.tok.padding_side = "left"
        if self.tok.pad_token is None:
            self.tok.pad_token = self.tok.eos_token
        extra = {}
        if load_in_4bit:
            from transformers import BitsAndBytesConfig
            extra["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16)
        self.m = AutoModelForCausalLM.from_pretrained(model, torch_dtype=dtype, device_map="auto", token=secret("HF_TOKEN"), **extra)
        self.batch_size = batch_size

    def _generate(self, prompts, params):
        import torch
        out = []
        for i in range(0, len(prompts), self.batch_size):
            chunk = prompts[i:i + self.batch_size]
            texts = [self.tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True, **self.chat_template_kwargs)
                     for m in chunk]
            enc = self.tok(texts, return_tensors="pt", padding=True).to(self.m.device)
            with torch.no_grad():
                gen = self.m.generate(**enc, max_new_tokens=params["max_new_tokens"],
                                      do_sample=params["temperature"] > 0,
                                      temperature=params["temperature"] if params["temperature"] > 0 else None,
                                      pad_token_id=self.tok.pad_token_id)
            # keep special tokens so strip_reasoning can find gpt-oss channel markers, then drop padding/eos
            for t in self.tok.batch_decode(gen[:, enc["input_ids"].shape[1]:], skip_special_tokens=False):
                for tok in {self.tok.eos_token, self.tok.pad_token} - {None}:
                    t = t.replace(tok, "")
                out.append(strip_reasoning(t))
        return out

    def release(self):
        del self.m
        super().release()


class VLLMLLM(LLM):
    provider = "vllm"

    def __init__(self, model, gpu_memory_utilization=0.85, max_model_len=8192, dtype="auto", quantization=None, **kw):
        super().__init__(model, **kw)
        from vllm import LLM as V
        if secret("HF_TOKEN"):
            os.environ.setdefault("HF_TOKEN", secret("HF_TOKEN"))
        self.v = V(model=model, gpu_memory_utilization=gpu_memory_utilization, max_model_len=max_model_len,
                   dtype=dtype, quantization=quantization, enforce_eager=kw.get("enforce_eager", False),
                   enable_prefix_caching=True)  # prompts share long instruction/vocabulary prefixes

    def _generate(self, prompts, params):
        from vllm import SamplingParams
        sp = SamplingParams(max_tokens=params["max_new_tokens"], temperature=params["temperature"])
        res = self.v.chat(prompts, sp, use_tqdm=True)
        return [strip_reasoning(r.outputs[0].text) for r in res]

    def release(self):
        try:
            from vllm.distributed.parallel_state import destroy_model_parallel
            destroy_model_parallel()
        except Exception:
            pass
        del self.v
        super().release()


class QuotaExhausted(RuntimeError):
    """The provider refuses calls because the account's quota is used up; retrying will not help."""

    def __init__(self, msg):
        super().__init__(f"quota used up: {msg}\nEvery finished call is cached, so re-running continues where this "
                         "stopped. Try again later, or switch provider in the config (e.g. OpenRouter).")


def is_quota_error(e):
    s = f"{type(e).__name__} {e}".lower()
    return "exceeds your available quota" in s or "insufficient_quota" in s or "insufficient credits" in s


class OpenAILLM(LLM):
    """OpenAI-compatible chat API. With base_url/key_env it also serves OpenRouter, e.g.
    base_url: https://openrouter.ai/api/v1, key_env: OPENROUTER_API_KEY (an environment variable or Colab secret)."""
    provider = "openai"

    def __init__(self, model, workers=4, base_url=None, key_env="OPENAI_API_KEY", **kw):
        super().__init__(model, **kw)
        from openai import OpenAI
        key = secret(key_env)
        if not key:
            raise RuntimeError(f"Set {key_env} as an environment variable or a Colab secret.")
        self.client = OpenAI(api_key=key, base_url=base_url)
        self.workers, self.base_url = workers, base_url

    @property
    def key(self):
        return f"{self.provider}:{self.base_url or 'openai'}:{self.model}"

    def _one(self, messages, params):
        for attempt in range(5):
            try:
                kw = {"model": self.model, "messages": messages}
                kw["max_tokens" if self.base_url else "max_completion_tokens"] = params["max_new_tokens"]
                if params["temperature"] is not None and not self.model.startswith(("o1", "o3", "o4", "gpt-5")):
                    kw["temperature"] = params["temperature"]
                r = self.client.chat.completions.create(**kw)
                return r.choices[0].message.content or ""
            except Exception as e:  # rate limits, transient errors
                if is_quota_error(e):
                    raise QuotaExhausted(str(e)[:300]) from None
                if attempt == 4:
                    return f"<<error: {type(e).__name__}: {str(e)[:200]}>>"
                time.sleep(2 ** attempt * 3)

    def _stream(self, prompts, params):
        return self._threaded(prompts, params)


class OpenRouterLLM(LLM):
    """OpenRouter's chat API over plain HTTPS (standard library only, no SDK). Key: OPENROUTER_API_KEY, from the
    environment or a Colab secret. Model ids as listed on openrouter.ai/models, e.g. google/gemini-2.5-flash."""
    provider = "openrouter"
    URL = "https://openrouter.ai/api/v1"

    def __init__(self, model, workers=8, key_env="OPENROUTER_API_KEY", structured=False, **kw):
        super().__init__(model, **kw)
        self.api_key = secret(key_env)
        if not self.api_key:
            raise RuntimeError(f"Set {key_env}, e.g. `export {key_env}=sk-or-...` in the terminal.")
        # structured=False (default): plain JSON mode; the format is described in the prompt and our code parses,
        # normalizes and validates the answer. structured=True: also ask the provider to enforce the JSON Schema.
        self.workers, self.structured = workers, structured

    @classmethod
    def available_models(cls):
        import urllib.request
        with urllib.request.urlopen(f"{cls.URL}/models", timeout=30) as r:
            return [m["id"] for m in json.load(r)["data"]]

    def _one(self, messages, params):
        body = {"model": self.model, "messages": messages, "max_tokens": params["max_new_tokens"]}
        if params["temperature"] is not None:
            body["temperature"] = params["temperature"]
        if params.get("schema") and not self.structured:  # JSON mode; the prompt describes the format
            body["response_format"] = {"type": "json_object"}
            return self._post(body)
        if params.get("schema"):  # constrained decoding: the answer must match the schema
            body["response_format"] = {"type": "json_schema",
                                       "json_schema": {"name": "answer", "strict": True, "schema": params["schema"]}}
            body["provider"] = {"require_parameters": True}  # only route to providers that enforce it
        out = self._post(body)
        if params.get("schema") and out.startswith("<<error: HTTP 400"):
            # the provider rejected the schema: fall back to JSON mode, and say why
            print(f"  {self.model}: structured output refused, falling back to JSON mode. Provider said: {out[:1500]}",
                  flush=True)
            body.pop("provider")
            body["response_format"] = {"type": "json_object"}
            out = self._post(body)
        return out

    def _post(self, body):
        import urllib.error
        import urllib.request
        req = urllib.request.Request(f"{self.URL}/chat/completions", data=json.dumps(body).encode(), method="POST",
                                     headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"})
        for attempt in range(5):
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    d = json.load(r)
                if "error" in d:
                    raise RuntimeError(str(d["error"])[:300])
                return strip_reasoning(d["choices"][0]["message"].get("content") or "")
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="replace")[:2000]  # long enough to keep the provider's own explanation
                if e.code == 402 or is_quota_error(RuntimeError(msg)):  # 402 = out of credits
                    raise QuotaExhausted(msg) from None
                if e.code in (400, 401, 403, 404) or attempt == 4:  # bad request, key or model: retrying won't help
                    return f"<<error: HTTP {e.code}: {msg}>>"
            except Exception as e:  # timeouts, rate limits, transient errors
                if attempt == 4:
                    return f"<<error: {type(e).__name__}: {str(e)[:200]}>>"
            time.sleep(2 ** attempt * 3)

    def _stream(self, prompts, params):
        return self._threaded(prompts, params)


class ColabAILLM(LLM):
    """Gemini models built into Colab (google.colab.ai): no API key, no GPU. Run inside the notebook kernel.
    The service fixes its own sampling settings, so outputs are not guaranteed to be deterministic."""
    provider = "colab_ai"

    def __init__(self, model="google/gemini-3.5-flash", workers=4, retries=6, **kw):
        super().__init__(model, **kw)
        self.workers, self.retries = workers, retries
        self._limit_kw = None

    @staticmethod
    def available_models():
        from google.colab import ai  # type: ignore
        return ai.list_models()

    @staticmethod
    def limit_keyword():
        """The keyword generate_text accepts for an output-token cap, if any. The service reserves quota by the cap,
        so without one a single call can be refused when little quota is left."""
        import inspect
        from google.colab import ai  # type: ignore
        ps = inspect.signature(ai.generate_text).parameters
        for k in ("max_output_tokens", "max_tokens", "max_completion_tokens"):
            if k in ps:
                return k
        return "max_output_tokens" if any(p.kind == p.VAR_KEYWORD for p in ps.values()) else None

    def _one(self, messages, params):
        from google.colab import ai  # type: ignore
        if self._limit_kw is None:
            self._limit_kw = self.limit_keyword() or ""
        extra = {self._limit_kw: params["max_new_tokens"]} if self._limit_kw else {}
        text = "\n\n".join(m["content"] if m["role"] == "user" and i == len(messages) - 1 and len(messages) == 1
                            else f"[{m['role'].upper()}]\n{m['content']}" for i, m in enumerate(messages))
        for attempt in range(self.retries):
            try:
                return ai.generate_text(text, model_name=self.model, **extra) or ""
            except Exception as e:  # quota or transient errors: back off and retry
                if is_quota_error(e):
                    raise QuotaExhausted(str(e)[:300]) from None
                if attempt == self.retries - 1:
                    return f"<<error: {type(e).__name__}: {str(e)[:200]}>>"
                time.sleep(min(90, 5 * 2 ** attempt))

    def _stream(self, prompts, params):
        return self._threaded(prompts, params)


PROVIDERS = {"stub": StubLLM, "hf": HFLLM, "vllm": VLLMLLM, "openai": OpenAILLM, "colab_ai": ColabAILLM,
             "openrouter": OpenRouterLLM}


def model_blocks(cfg):
    """{role: model config} for every model a config names (extraction, review or experiment config)."""
    out = {k: cfg[k] for k in ("triage_model", "model") if isinstance(cfg.get(k), dict)}
    out.update({k: v for k, v in (cfg.get("models") or {}).items() if isinstance(v, dict)})
    return out


def check_available(cfg):
    """Fail early, before any paid call, if a configured model is not offered by its provider."""
    listings = {}
    for role, m in model_blocks(cfg).items():
        prov = PROVIDERS.get(m.get("provider"))
        if prov not in (OpenRouterLLM, ColabAILLM):
            continue
        if prov not in listings:
            listings[prov] = [str(x) for x in prov.available_models()]
        if m["model"] not in listings[prov]:
            near = [x for x in listings[prov] if m["model"].split("/")[-1].split("-")[0] in x][:8]
            raise ValueError(f"{role}: {m['model']!r} is not offered by {prov.provider}. Similar: {near}")
    return True


if __name__ == "__main__":  # python -m rtform.models check <config.yaml> ...
    import sys
    import yaml
    for p in sys.argv[2:]:
        check_available(yaml.safe_load(Path(p).read_text()))
        print(f"{p}: every model is available")


def make_llm(cfg, cache=None, responder=None):
    """cfg: {'provider': ..., 'model': ..., other provider kwargs}."""
    cfg = dict(cfg)
    prov = cfg.pop("provider")
    model = cfg.pop("model", prov)
    if prov == "stub":
        return StubLLM(model, responder=responder, cache=None, **cfg)
    return PROVIDERS[prov](model, cache=cache, **cfg)
