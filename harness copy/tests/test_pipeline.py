"""End-to-end test of the pipeline with stub models (no GPU, no API). Requires lean and isabelle."""
import json
import re
from pathlib import Path

import yaml

from rtform import oracle
from rtform.env import load_env
from rtform.items import load_items
from rtform.pipeline import run

HERE = Path(__file__).resolve().parent.parent


def make_responders(items):
    env = load_env()
    by_name = {i["name"]: i for i in items}
    states = {s["id"]: s for s in env["states"]}

    def item_in(text):
        return next((by_name[n] for n in sorted(by_name, key=len, reverse=True) if re.search(rf"\b{n}\b", text)), None)

    def formaliser(msgs):
        text = msgs[-1]["content"] if msgs[-1]["role"] == "user" else msgs[0]["content"]
        full = "\n".join(m["content"] for m in msgs)
        it = item_in(full)
        if "norm annotations" in msgs[0]["content"] or "Write ONE v0.6 norm annotation" in full:
            it = next(i for i in items if i["source_span"]["verbatim_text"] in full)
            return "```json\n" + json.dumps(it["record"]) + "\n```"
        target = "isabelle" if "Isabelle" in full[:400] else "lean"
        code = oracle.compile_record(it["record"], it["kind"], it["name"], env, states)[target]
        if "did not pass" in text or "refine" in text:
            return f"```{target}\n{code}```"
        # first attempt: break the Lean direct candidates so the refine loop has work to do
        return f"```{target}\n{code}\nthis is not valid syntax\n```" if target == "lean" else f"```{target}\n{code}```"

    def backtranslator(msgs):
        it = item_in(msgs[-1]["content"])
        return it["reference"] if it else "unknown"

    def judge(msgs):
        slots = re.findall(r"^- (\w+):", msgs[-1]["content"], flags=re.M)
        return "```json\n" + json.dumps({"slots": {s: "match" for s in slots}, "critical_error": False, "extra": []}) + "\n```"

    return {"formaliser": formaliser, "backtranslator": backtranslator, "judge": judge}


def test_smoke(tmp_path):
    cfg = yaml.safe_load((HERE / "configs/smoke.yaml").read_text())
    cfg["items"] = [str((HERE / p).resolve()) for p in cfg["items"]]
    items = [i for p in cfg["items"] for i in load_items(p)]
    r = run(cfg, root=tmp_path, responders=make_responders(items))
    rows = [json.loads(p.read_text()) for p in (tmp_path / "smoke" / "cands").glob("*.json")]
    assert rows
    oracle_ok = [c for c in rows if c["cond"] == "oracle" and c["check"]["status"] == "ok"]
    assert len(oracle_ok) == len([c for c in rows if c["cond"] == "oracle"])
    refined = [c for c in rows if c["cond"] == "direct_refine" and c["target"] == "lean"]
    assert refined and all(c["check"]["status"] == "ok" and c["iterations"] == 1 for c in refined)
    assert all("scores" in c for c in rows if c.get("code"))
    assert (tmp_path / "smoke" / "report.md").exists()
