"""Controls for the cold-protocol scorer (finalexp/cold.py), against the real Lean and Isabelle checkers.

A formalization that encodes the gold must score 1.0 (every probe proved_correct); one that encodes the phenomenon's
naive reading, with claims taken from it, must be 'proved_wrong' exactly where the naive reading differs from the gold;
a probe that adds a definition is refused by the probe parser."""
import json
import os
import re

import pytest

from finalexp import cold, items as I
from finalexp import config as C
from harness import normsynth as ns
from harness.ledger import RunLog
from harness.llm import Cache, Client

LABS = I.LABELS


def _ident(x):
    return re.sub(r"\W", "_", x).lower()


def lean_code(doc, norms, prio, closure):
    fs = [f["name"] for f in doc["facts"]]
    acts = [a["name"] for a in doc["actions"]]
    lines = ["structure Sit where"] + [f"  {_ident(f)} : Bool" for f in fs] + ["deriving DecidableEq", "",
             "inductive Act where"] + [f"  | {_ident(a)}" for a in acts] + ["deriving DecidableEq", "",
             "inductive Label where"] + [f"  | {l}" for l in LABS] + ["deriving DecidableEq", ""]
    body = ".undetermined"
    for s in ns.states(doc["facts"], doc.get("constraints", ())):
        for a in acts:
            v = I.label(ns.verdict(norms, prio, s, a, (), closure))
            cond = " && ".join([f"{'' if s[f] else '!'}s.{_ident(f)}" for f in fs] + [f"a == .{_ident(a)}"])
            body = f"if {cond} then .{v} else {body}"
    lines += ["instance : BEq Act := ⟨fun x y => decide (x = y)⟩", "",
              f"def verdict (s : Sit) (a : Act) : Label :=\n  {body}", ""]
    return "\n".join(lines)


def lean_probe(doc, sits, claims):
    fs = [f["name"] for f in doc["facts"]]
    thms = [f"theorem probe_{s['sid']} : verdict ⟨{', '.join('true' if s['facts'][f] else 'false' for f in fs)}⟩ "
            f".{_ident(s['action'])} = .{claims[s['sid']]} := by decide" for s in sits]
    ans = [{"situation": s["sid"], "label": claims[s["sid"]], "theorem": f"probe_{s['sid']}", "inexpressible": False} for s in sits]
    return f"```json\n{json.dumps({'answers': ans})}\n```\n```lean\n" + "\n\n".join(thms) + "\n```"


def isa_code(doc, norms, prio, closure):
    fs = [f["name"] for f in doc["facts"]]
    acts = [a["name"] for a in doc["actions"]]
    cases = []
    for s in ns.states(doc["facts"], doc.get("constraints", ())):
        for a in acts:
            v = I.label(ns.verdict(norms, prio, s, a, (), closure))
            cases.append(f'"verdict (Sit {" ".join("True" if s[f] else "False" for f in fs)}) A_{_ident(a)} = L_{v}"')
    return ("theory Ctrl imports Main begin\n\n"
            f"datatype sit = Sit {' '.join('bool' for _ in fs)}\n"
            f"datatype act = {' | '.join('A_' + _ident(a) for a in acts)}\n"
            f"datatype label = {' | '.join('L_' + l for l in LABS)}\n\n"
            "fun verdict :: \"sit \\<Rightarrow> act \\<Rightarrow> label\" where\n  " + "\n| ".join(cases) +
            ("\n| \"verdict _ _ = L_undetermined\"" if doc.get("constraints") else "") + "\n\nend\n")


def isa_probe(doc, sits, claims):
    fs = [f["name"] for f in doc["facts"]]
    thms = [f'lemma probe_{s["sid"]}: "verdict (Sit {" ".join("True" if s["facts"][f] else "False" for f in fs)}) '
            f'A_{_ident(s["action"])} = L_{claims[s["sid"]]}" by simp' for s in sits]
    ans = [{"situation": s["sid"], "label": claims[s["sid"]], "theorem": f"probe_{s['sid']}", "inexpressible": False} for s in sits]
    return f"```json\n{json.dumps({'answers': ans})}\n```\n```isabelle\n" + "\n\n".join(thms) + "\n```"


def run_control(tmp_path, target, naive):
    it = next(i for i in ns.synth() if i["phenomenon"] == "undercutter")
    task = I.t1_task(it)
    norms, prio = (it["naive"]["norms"], it["naive"]["prio"]) if naive else (it["norms"], it["prio"])
    claims = {s["sid"]: I.label(ns.verdict(norms, prio, s["facts"], s["action"], (), None)) for s in task["situations"]}
    code = (lean_code if target == "lean" else isa_code)(it, norms, prio, None)
    probe = (lean_probe if target == "lean" else isa_probe)(it, task["situations"], claims)

    def resp(messages):
        last = messages[-1]["content"]
        if "It is frozen" in last:
            return probe
        if "Formalize the following norms faithfully" in last:
            return f"```{'lean' if target == 'lean' else 'isabelle'}\n{code}\n```"
        if "Judge only its STATEMENT" in last:
            return json.dumps({"checks": [{"theorem": t, "faithful": "yes"} for t in re.findall(r"^\[(probe_\d+)\]", last, re.M)]})
        return "1. rule"
    log = RunLog(tmp_path / "run", "ctrl", stub=True)
    cache = Cache(tmp_path / "c.sqlite")
    mk = lambda role: Client(role, "stub/model", log, cache, responder=resp)
    cl = {"m": mk("formalizer"), "informalizer": mk("inf"), "judge": mk("judge"),
          **{"voter_" + v: mk("voter_" + v) for v in C.FAITH_VOTERS}}
    rn = cold.Runner(task, "m", target, cl, log, 1, ["zero_shot"])
    picks, cands = rn.run()
    return task, claims, cands[picks["zero_shot"]]


@pytest.mark.parametrize("target", ["lean", "isabelle"])
def test_cold_scorer_controls(tmp_path, target):
    if target == "isabelle" and not os.environ.get("ISABELLE_BIN"):
        pytest.skip("ISABELLE_BIN not set")
    task, _, c = run_control(tmp_path, target, naive=False)
    assert c["accepted"], c["errors"]
    assert c["score"] == 1.0, [r for r in c["probe"]["rows"] if r["category"] != "proved_correct"]
    task, claims, c = run_control(tmp_path / "n", target, naive=True)
    for r, s in zip(c["probe"]["rows"], task["situations"]):
        assert r["category"] == ("proved_correct" if claims[s["sid"]] == s["gold"] else "proved_wrong"), r
    assert any(r["category"] == "proved_wrong" for r in c["probe"]["rows"])


def test_probe_ban_list():
    assert cold.probe_banned("def x := 1\ntheorem probe_1 : True := trivial", "lean")
    assert cold.probe_banned("theorem probe_1 : True := by sorry", "lean")
    assert not cold.probe_banned("theorem probe_1 : True := trivial", "lean")
    assert cold.probe_banned('definition y where "y = 1"\nlemma probe_1: "True" by simp', "isabelle")
    assert not cold.probe_banned('lemma probe_1: "True" by simp', "isabelle")


def test_library_prompt_modules_import():
    """every module the library prompts name must import in our checkers (a nonexistent example,
    Mathlib.Logic.Basic, once sent Qwen into failures that were our fault)."""
    import shutil
    from harness.paths import PROMPTS
    lean = (PROMPTS / "libraries_lean.md").read_text()
    # the modules the prompt tells the model to import (namespaces such as ShallowDeontic.SDL come with them)
    mods = sorted(set(re.findall(r"[Ii]mport (?:as )?`(?:import )?([A-Z][A-Za-z0-9_.]+)`", lean))
                  | set(re.findall(r"`(Mathlib\.[A-Za-z0-9_.]+)`", lean)) | set(re.findall(r"\(also `([A-Z][A-Za-z0-9_.]+)`", lean)))
    assert {"Mathlib.Order.Basic", "Cslib.Logics.Modal.Unimodal.Lean.Basic", "ShallowDeontic"} <= set(mods), mods
    r = cold.check_code("libprompt_lean", "lean", "".join(f"import {m}\n" for m in mods) + "#check 1\n")
    assert r.get("status") == "ok", (mods, cold.errors_text(r)[:500])
    if not (os.environ.get("ISABELLE_BIN") and shutil.which(os.environ["ISABELLE_BIN"]) or os.path.exists(os.environ.get("ISABELLE_BIN", ""))):
        pytest.skip("Isabelle not available")
    isa = (PROMPTS / "libraries_isabelle.md").read_text()
    thys = sorted(set(re.findall(r"`(LogiKEy\.[A-Za-z0-9_]+)`", isa)) - {"LogiKEy.IO1"})
    for t in thys:                                   # LogiKEy theories clash in notation: import one at a time
        r = cold.check_code("libprompt_isa_" + t.split(".")[1], "isabelle",
                            f'theory Item\n  imports Main "{t}"\nbegin\nlemma "True" by simp\nend\n')
        assert r.get("status") == "ok", (t, cold.errors_text(r)[:500])


def test_claude_never_formalizes_claudes_constitution():
    """no stage builds a Claude job on Claude's Constitution (nor a GPT job on the Model Spec), and the
    guard that runs before every stage refuses such a job even if one were built."""
    from finalexp import main as M
    if not (C.DATA / "t3_reference.jsonl").exists():
        pytest.skip("real T3 reference not present")
    for st in ("main", "sol_rest", "ladder", "claude_smoke", "claude_t1", "claude_ms", "claude_ladder"):
        jobs = M.check_assignment(M.jobs_for(st))
        for t, m, *_ in jobs:
            assert not (m == "claude" and (t["id"].startswith("cc") or t.get("phenomenon") == "cc")), (st, t["id"])
            assert not (m in ("sol", "luna") and t["id"].startswith("ms")), (st, t["id"])
    assert all(t["id"].startswith("ms") for t, *_ in M.jobs_for("claude_ms"))
    assert len(M.jobs_for("claude_t1")) == 116 and len(M.jobs_for("claude_ms")) == 62
    cc = next(t for t in M.t3_tasks() if t["id"].startswith("cc"))
    for fake in (cc, {**cc, "id": "x_" + cc["id"]}):          # caught by the id prefix or by the document field
        with pytest.raises(SystemExit):
            M.check_assignment([(fake, "claude", "lean", 3, C.COLD_TECHS, False)])
    assert ("claude", "cc") in C.FORBIDDEN and "claude" not in C.DOC_FORMALIZERS["cc"]


def test_bt_judge_requests_match_the_formalization_stages():
    """the bt_judge stage must send byte-identical back-translation and judge requests (so earlier ones come from
    the cache), judge only accepted formalizations, once per distinct code, and never call a formalizer."""
    from finalexp import btjudge as B
    assert cold.bt_msgs("lean", "x")[1]["content"].startswith("List, as numbered plain-English sentences")
    assert "BACK-TRANSLATION" in cold.judge_msgs("t", "b")[1]["content"]
    src = open(B.__file__).read()
    assert 'cl["informalizer"]' in src and 'cl["judge"]' in src
    assert not any(f'cl["{m}"]' in src for m in C.FORMALIZERS)
    jobs = B.jobs()
    keys = [(j["stage"], j["uid"], j["code_sha"]) for j in jobs]
    assert len(keys) == len(set(keys))
    for j in jobs[:200]:
        assert j["code"].strip() and j["cids"]


def test_document_ladder_and_tags():
    """The document ladder is Qwen on every chunk of both documents (Qwen may formalize both); the tagging stage calls
    no formalizer and turns three voters' features into a 2-of-3 majority and a reference/normative group."""
    from finalexp import main as M
    from finalexp import t3tags as TT
    if not (C.DATA / "t3_reference.jsonl").exists():
        pytest.skip("real T3 reference not present")
    jobs = M.check_assignment(M.jobs_for("ladder_docs"))
    assert {m for _, m, *_ in jobs} == {"qwen"}
    assert {t["id"] for t, *_ in jobs} == {t["id"] for t in M.t3_tasks()}
    assert all(techs == C.LADDER_RUNGS for *_, techs, _j in jobs)
    src = open(TT.__file__).read()
    assert not any(f'cl["{m}"]' in src for m in C.FORMALIZERS)
    assert set(TT.NONMONOTONE) == set(TT.FEATURES) - {"conditional"}
    assert "t3_tags" in C.CAPS and "ladder_docs" in C.CAPS
