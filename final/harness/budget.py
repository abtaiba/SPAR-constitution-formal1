"""Hard spending cap. Applies to real OpenRouter calls only; stub and cached calls are free.

Every real call is appended to experiments/spend.jsonl with OpenRouter's reported cost. Before a call is sent, its
worst case (prompt tokens at the input price + max_tokens at the output price, from the public price list) is reserved;
if the total cap or the current stage's cap would be exceeded, BudgetExhausted is raised instead of sending.
The ledger is cumulative across invocations, so re-running a stage cannot spend its share twice.

Environment (set by run.sh):
  DEC2_BUDGET_USD      total cap over all of spend.jsonl (default: no cap when unset, so plain harness calls still work)
  DEC2_STAGE           stage name recorded on each entry (e.g. suff)
  DEC2_STAGE_CAP_USD   cap for entries of that stage
"""
import json
import os
import threading

from .ledger import now
from .paths import EXPERIMENTS

SPEND = EXPERIMENTS / "spend.jsonl"
_LOCK = threading.Lock()
_RESERVED = 0.0          # in-flight worst-case reservations in this process (parallel workers)


class QuotaExhausted(RuntimeError):
    """The account is out of credit (HTTP 402)."""


class BudgetExhausted(QuotaExhausted):
    """A dec2 spending cap was reached: stops runs exactly like an empty account; finished calls stay cached."""


def _f(name):
    v = os.environ.get(name)
    return float(v) if v not in (None, "") else None


def spent(stage=None):
    if not SPEND.exists():
        return 0.0
    tot = 0.0
    for line in SPEND.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            if stage is None or r.get("stage") == stage:
                tot += r.get("cost") or 0.0
    return tot


def worst_case(model, prompt_chars, max_tokens):
    from .llm import model_info
    p = (model_info().get(model) or {}).get("pricing") or {}
    pin, pout = float(p.get("prompt") or 0), float(p.get("completion") or 0)
    return (prompt_chars / 3.0) * pin + max_tokens * pout   # ~3 chars per token: deliberately pessimistic


def reserve(model, prompt_chars, max_tokens):
    """Returns the reserved amount; raises BudgetExhausted if a cap would be exceeded."""
    global _RESERVED
    cap, stage, scap = _f("DEC2_BUDGET_USD"), os.environ.get("DEC2_STAGE"), _f("DEC2_STAGE_CAP_USD")
    if cap is None and scap is None:
        return 0.0
    w = worst_case(model, prompt_chars, max_tokens)
    with _LOCK:
        if cap is not None and spent() + _RESERVED + w > cap:
            raise BudgetExhausted(f"total cap ${cap:.2f}: spent ${spent():.2f}, next call could cost up to ${w:.2f}")
        if scap is not None and stage and spent(stage) + _RESERVED + w > scap:
            raise BudgetExhausted(f"stage '{stage}' cap ${scap:.2f}: spent ${spent(stage):.2f}, "
                                  f"next call could cost up to ${w:.2f}")
        _RESERVED += w
    return w


def settle(reserved, cost, model, role, run_id):
    """Release the reservation and record the actual cost (also when the call failed: failed calls can still bill)."""
    global _RESERVED
    with _LOCK:
        _RESERVED = max(0.0, _RESERVED - reserved)
        SPEND.parent.mkdir(parents=True, exist_ok=True)
        with SPEND.open("a") as f:
            f.write(json.dumps({"ts": now(), "stage": os.environ.get("DEC2_STAGE"), "run_id": run_id,
                                "role": role, "model": model,
                                # unknown cost (not reported) counts as the worst case, never as free
                                "cost": float(cost) if cost is not None else reserved,
                                "cost_reported": cost is not None}) + "\n")


def status():
    cap, stage, scap = _f("DEC2_BUDGET_USD"), os.environ.get("DEC2_STAGE"), _f("DEC2_STAGE_CAP_USD")
    s = f"spent so far (all real runs): ${spent():.2f}" + (f" of ${cap:.2f} cap" if cap is not None else "")
    if stage and scap is not None:
        s += f"; stage '{stage}': ${spent(stage):.2f} of ${scap:.2f}"
    return s


if __name__ == "__main__":
    print(status())
