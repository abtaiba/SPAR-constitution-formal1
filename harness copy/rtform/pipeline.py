"""The round-trip experiment, run stage by stage over all candidates so each model is loaded once and batched.

A candidate is (item, target, condition). Conditions:
  oracle            gold annotation -> deterministic compiler (no model)                 upper bound
  mut_<how>         gold annotation with one injected error -> compiler                  evaluator sanity check
  direct            clause -> formalizer, zero-shot                                       baseline
  direct_fewshot    clause + k worked examples -> formalizer                              baseline
  schema            clause -> formalizer writes a v0.6 annotation -> formalizes it       schema-mediated
  direct_refine     direct + PEIRCE loop: prover errors and soft critiques fed back       refinement
  schema_refine     schema + PEIRCE loop

Stages (each resumable; outputs under runs/<run_id>/):
  formalise    annotations (schema condition), round-0 formalizations, checks, refinement rounds  (formalizer, provers)
  backtranslate  sanitise each theory, back-translate it to one sentence           (back-translator model)
  compare      lexical / NLI / embedding / slot-level judge vs the reference      (judge model, NLI model)
  report       aggregate tables
"""
import json
import time
from pathlib import Path

from . import check as checker
from . import compare as cmp
from . import paths
from .dataset.answer_schema import record_schema
from .dataset.compact import build_annotation
from .critique import soft_critique
from .env import describe_slice, env_slice, load_env, vocabulary_text
from .items import load_items, mutate, slots
from .models import Cache, make_llm
from .oracle import OracleError, compile_record
from .prompts import TARGET, extract_json, prelude, render, fill
from .sanitise import sanitise
from .validate import validate

LLM_CONDS = {"direct", "direct_fewshot", "schema", "direct_refine", "schema_refine"}
BASE = {"direct_refine": "direct", "schema_refine": "schema"}


class Run:
    def __init__(self, cfg, root=None, responders=None):
        self.cfg = cfg
        self.dir = Path(root or cfg.get("runs_dir", "runs")) / cfg["run_id"]
        for sub in ("cands", "records"):
            (self.dir / sub).mkdir(parents=True, exist_ok=True)
        self.env = load_env()
        self.states = {s["id"]: s for s in self.env["states"]}
        self.cache = Cache(cfg.get("cache", self.dir / "cache.sqlite"))
        self.responders = responders or {}
        self.llms = {}
        items = []
        base = Path(cfg.get("base_dir", "."))  # item paths are relative to the harness folder
        for src in ([cfg["items"]] if isinstance(cfg["items"], str) else cfg["items"]):
            items += load_items(base / src)
        if cfg.get("reference") == "source":  # compare back-translations with the document's own words
            for it in items:
                sp = it["source_span"]
                it["reference"] = (sp["lead_in"] + " " if sp.get("lead_in") else "") + sp["verbatim_text"]
        self.fewshot = [i for i in items if i.get("split") == "fewshot"]
        splits = set(cfg.get("splits", ["gold"]))
        self.items = [i for i in items if i.get("split", "gold") in splits]
        if cfg.get("only_docs"):
            self.items = [i for i in self.items if i["doc"] in cfg["only_docs"]]
        if cfg.get("limit"):
            self.items = self.items[: cfg["limit"]]
        self.by_id = {i["item_id"]: i for i in self.items}
        self.log(f"{len(self.items)} items, {len(self.fewshot)} few-shot examples")
        (self.dir / "manifest.json").write_text(json.dumps(
            {"config": cfg, "n_items": len(self.items), "items": [i["item_id"] for i in self.items],
             "started": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=2, default=str))

    # ------------------------------------------------------------ plumbing
    def log(self, msg):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        print(line, flush=True)
        with open(self.dir / "log.txt", "a") as f:
            f.write(line + "\n")

    def llm(self, role):
        if role not in self.llms:
            mcfg = self.cfg["models"][role]
            self.log(f"loading {role}: {mcfg.get('provider')} {mcfg.get('model', '')}")
            self.llms[role] = make_llm(mcfg, cache=self.cache, responder=self.responders.get(role))
        return self.llms[role]

    def release(self, role):
        if role in self.llms:
            u = self.llms[role].usage
            self.log(f"{role} usage: {u}")
            self.llms.pop(role).release()

    def cid(self, item_id, target, cond):
        return f"{item_id}__{target}__{cond}"

    def load(self, cid):
        p = self.dir / "cands" / f"{cid}.json"
        return json.loads(p.read_text()) if p.exists() else None

    def save(self, c):
        (self.dir / "cands" / f"{c['cid']}.json").write_text(json.dumps(c, indent=1, ensure_ascii=False, default=str))

    def all_cands(self):
        out = []
        for it in self.items:
            for t in self.cfg["targets"]:
                for cond in self.conditions(it):
                    c = self.load(self.cid(it["item_id"], t, cond))
                    if c:
                        out.append(c)
        return out

    def conditions(self, it):
        conds = list(self.cfg["conditions"])
        if it["kind"] != "norm":  # the record prompt and mutations are written for regulative norms
            conds = [c for c in conds if c not in ("schema", "schema_refine")]
        else:
            conds += [f"mut_{m}" for m in self.cfg.get("mutations", []) if mutate(it, m) is not None]
        return conds

    def vocab(self, it):
        if self.cfg.get("vocab", "slice") == "full":
            return vocabulary_text(self.env, it["doc"])
        if self.cfg.get("vocab") == "none":
            return "(none given; choose your own descriptive names)"
        return describe_slice(env_slice(it["record"], self.env))

    def payload_vars(self, it):
        sp = it["source_span"]
        return {"doc_title": it["doc_title"], "section": " > ".join(sp.get("section_path", [])) or "?",
                "lead_in": (sp["lead_in"] + "\n") if sp.get("lead_in") else "", "text": sp["verbatim_text"]}

    # ------------------------------------------------------------ stage: formalise
    def stage_formalise(self):
        self.oracles()
        if {"schema", "schema_refine"} & set(self.cfg["conditions"]):
            self.records()
        self.round0()
        self.check_pending()
        if {"direct_refine", "schema_refine"} & set(self.cfg["conditions"]):
            self.refine()
        self.release("formaliser")

    def oracles(self):
        n = 0
        for it in self.items:
            for t in self.cfg["targets"]:
                for cond in self.conditions(it):
                    if not (cond == "oracle" or cond.startswith("mut_")):
                        continue
                    cid = self.cid(it["item_id"], t, cond)
                    if self.load(cid):
                        continue
                    src = it if cond == "oracle" else mutate(it, cond[4:])
                    c = {"cid": cid, "item_id": it["item_id"], "target": t, "cond": cond, "history": []}
                    try:
                        out = compile_record(src["record"], it["kind"], it["name"], self.env, self.states)
                        c.update(code=out[t], witness=out["witness"], check=None)
                    except OracleError as e:
                        c.update(code=None, check={"status": "oracle_error", "errors": str(e)})
                    self.save(c)
                    n += 1
        self.log(f"oracle/mutation candidates compiled: {n}")

    def fewshot_block(self, target, k):
        exs = []
        for ex in self.fewshot[:k]:
            try:
                code = compile_record(ex["record"], ex["kind"], ex["name"], self.env, self.states)[target]
            except OracleError:
                continue
            exs.append(f"EXAMPLE (norm name `{ex['name']}`)\n" + fill("payload_direct", **self.payload_vars(ex))
                       + f"\n```{TARGET[target]['fence']}\n{code}```\n")
        return ("WORKED EXAMPLES:\n\n" + "\n".join(exs) + "\nNOW YOUR TASK.\n\n") if exs else ""

    def records(self):
        todo = [it for it in self.items if it["kind"] == "norm" and not (self.dir / "records" / f"{it['item_id']}.json").exists()]
        if not todo:
            return
        self.log(f"schema-mediated: writing norm annotations for {len(todo)} items")
        msgs = [render("record", vocabulary=self.vocab(it), examples="", **self.payload_vars(it)) for it in todo]
        schema = record_schema(self.env)  # structured output: symbols and enums constrained by the vocabulary
        outs = self.llm("formaliser").generate(msgs, schemas=[schema] * len(msgs),
                                               max_new_tokens=self.cfg.get("record_tokens", 1200))
        results = {}
        for it, m, o in zip(todo, msgs, outs):
            results[it["item_id"]] = self._parse_record(it, o) + (m, o)
        for _ in range(self.cfg.get("record_repairs", 1)):
            bad = [(it, results[it["item_id"]]) for it in todo if results[it["item_id"]][1]]
            if not bad:
                break
            fix = [r[2] + [{"role": "assistant", "content": r[3]},
                           {"role": "user", "content": "The annotation has problems:\n- " + "\n- ".join(r[1][:12])
                            + "\nReturn the corrected annotation. Give each symbol the number of arguments listed."}] for _, r in bad]
            outs = self.llm("formaliser").generate(fix, schemas=[schema] * len(fix),
                                                   max_new_tokens=self.cfg.get("record_tokens", 1200))
            for (it, _), m, o in zip(bad, fix, outs):
                results[it["item_id"]] = self._parse_record(it, o) + (m, o)
        for it in todo:
            rec, errs, _, raw = results[it["item_id"]]
            (self.dir / "records" / f"{it['item_id']}.json").write_text(
                json.dumps({"record": rec, "errors": errs, "valid": not errs, "raw": raw}, indent=1, ensure_ascii=False))

    def _parse_record(self, it, text):
        u = extract_json(text)
        if not isinstance(u, dict):
            return None, ["output is not a JSON object"]
        try:
            kind, rec, _, errs = build_annotation({**u, "kind": "norm"}, it["source_span"])
        except Exception as e:  # a malformed field
            return None, [f"malformed annotation: {type(e).__name__}: {e}"[:200]]
        rec["id"] = it["record"].get("id", "N1")
        return rec, errs + validate(rec, "norm", self.env)

    def syntax_block(self, target):
        """One compiled theory for a fixed, unrelated norm, shown in every condition as a template for the prelude."""
        if not self.cfg.get("syntax_example", True):
            return ""
        ex = (paths.PROMPTS / f"syntax_{target}.md").read_text()
        clause, code = ex.split("\n\n", 1)
        idiom = ("\nAs in the example, make State fields Bool, write the guard inline as `fun s => (<Bool expression>) = true`, "
                 "and prove nonvacuity with an explicit witness state and `by decide`. A guard defined as a `Prop` "
                 "makes `decide` fail with \"failed to synthesize Decidable\".\n" if target == "lean" else "")
        return ("SYNTAX EXAMPLE (an unrelated norm; it shows how to use the prelude. Declare your own vocabulary; do "
                f"not copy its names unless they fit your clause.)\n{clause}\n```{TARGET[target]['fence']}\n{code}```\n"
                f"{idiom}\n")

    def formalise_prompt(self, it, target, cond):
        base = BASE.get(cond, cond)
        pv = self.payload_vars(it)
        if base == "schema":
            r = json.loads((self.dir / "records" / f"{it['item_id']}.json").read_text())["record"] or {}
            keep = {k: r[k] for k in ("type", "bearer", "standalone", "action", "guard", "due", "strength", "overridable_by") if k in r}
            payload = fill("payload_schema", record=json.dumps(keep, indent=1, ensure_ascii=False), **pv)
        else:
            payload = fill("payload_direct", **pv)
        examples = self.syntax_block(target)
        if base == "direct_fewshot":
            examples += self.fewshot_block(target, self.cfg.get("fewshot_k", 2))
        return render("formalise", name=it["name"], prelude=prelude(target), vocabulary=self.vocab(it),
                      examples=examples, payload=payload, **TARGET[target])

    def round0(self):
        jobs = []
        for it in self.items:
            for t in self.cfg["targets"]:
                for cond in self.conditions(it):
                    if cond in LLM_CONDS and not self.load(self.cid(it["item_id"], t, cond)):
                        jobs.append((it, t, cond, self.formalise_prompt(it, t, cond)))
        if not jobs:
            return
        self.log(f"round 0: {len(jobs)} formalizations")
        outs = self.llm("formaliser").generate([j[3] for j in jobs], max_new_tokens=self.cfg.get("formal_tokens", 2048))
        for (it, t, cond, msgs), o in zip(jobs, outs):
            self.save({"cid": self.cid(it["item_id"], t, cond), "item_id": it["item_id"], "target": t, "cond": cond,
                       "messages": msgs + [{"role": "assistant", "content": o}], "code": checker.strip_fences(o),
                       "check": None, "iterations": 0, "history": []})

    def check_pending(self):
        pend = [c for c in self.all_cands() if c.get("code") and c.get("check") is None]
        if not pend:
            return
        self.log(f"checking {len(pend)} candidates")
        for c in [c for c in pend if c["target"] == "lean"]:
            c["check"] = checker.check_lean(c["code"], timeout=self.cfg.get("lean_timeout", 120))
        isa = [c for c in pend if c["target"] == "isabelle"]
        for i in range(0, len(isa), self.cfg.get("isabelle_batch", 40)):
            chunk = isa[i:i + self.cfg.get("isabelle_batch", 40)]
            res = checker.check_isabelle_batch([(f"S{j}_{c['item_id']}".replace("-", "_"), c["code"]) for j, c in enumerate(chunk)],
                                               timeout=self.cfg.get("isabelle_timeout", 300), jobs=self.cfg.get("isabelle_jobs", 4))
            for (name, r), c in zip(res.items(), chunk):
                c["check"] = r
        for c in pend:
            it = self.by_id[c["item_id"]]
            c["soft"] = soft_critique(c["code"], c["target"], it, self.env)
            c["history"].append(c["check"]["status"])
            self.save(c)
        self.log("check status: " + json.dumps(_count(c["check"]["status"] for c in pend)))

    def refine(self):
        for r in range(1, self.cfg.get("refine", {}).get("max_iters", 3) + 1):
            # refine anything that fails, or compiles without its nonvacuity theorem (e.g. an empty theory)
            todo = [c for c in self.all_cands() if c["cond"] in BASE
                    and (c["check"]["status"] != "ok" or not c["check"].get("has_witness"))
                    and c.get("iterations", 0) < r and c["check"]["status"] != "not_run"]
            if not todo:
                break
            self.log(f"refine round {r}: {len(todo)} candidates")
            msgs = []
            for c in todo:
                ck = c["check"]
                fb = [f"Checker status: {ck['status']}."]
                if ck.get("errors"):
                    fb.append("Checker output:\n" + ck["errors"][:1800])
                if ck.get("banned"):
                    fb.append("Disallowed constructs present: " + ", ".join(ck["banned"]))
                if not ck.get("has_witness"):
                    fb.append(f"The theorem `{self.by_id[c['item_id']]['name']}_nonvacuous` is missing.")
                if self.cfg.get("refine", {}).get("soft_feedback", True):
                    fb += c.get("soft", {}).get("notes", [])
                msgs.append(c["messages"] + render("refine", feedback="\n\n".join(fb), name=self.by_id[c["item_id"]]["name"],
                                                    **TARGET[c["target"]]))
            outs = self.llm("formaliser").generate(msgs, max_new_tokens=self.cfg.get("formal_tokens", 2048))
            for c, m, o in zip(todo, msgs, outs):
                c.update(messages=m + [{"role": "assistant", "content": o}], code=checker.strip_fences(o), check=None, iterations=r)
                self.save(c)
            self.check_pending()

    # ------------------------------------------------------------ stage: backtranslate
    def stage_backtranslate(self):
        todo = [c for c in self.all_cands() if c.get("code") and "backtranslation" not in c]
        if not todo:
            return
        self.log(f"back-translating {len(todo)} theories")
        gl = self.cfg.get("backtranslate", {}).get("glossary", False)
        msgs = []
        for c in todo:
            c["sanitised"] = sanitise(c["code"], c["target"], drop_witness=self.cfg.get("backtranslate", {}).get("drop_witness", True))
            g = ("\nGLOSSARY of the vocabulary:\n" + describe_slice(env_slice(self.by_id[c["item_id"]]["record"], self.env)) + "\n") if gl else ""
            msgs.append(render("backtranslate", code=c["sanitised"], glossary=g, **TARGET[c["target"]]))
        outs = self.llm("backtranslator").generate(msgs, max_new_tokens=self.cfg.get("bt_tokens", 300))
        for c, o in zip(todo, outs):
            c["backtranslation"] = o.strip().strip('"').strip()
            self.save(c)
        self.release("backtranslator")

    # ------------------------------------------------------------ stage: compare
    def stage_compare(self):
        mcfg = self.cfg.get("metrics", {})
        todo = [c for c in self.all_cands() if c.get("backtranslation") is not None and "scores" not in c]
        if not todo:
            return
        self.log(f"scoring {len(todo)} back-translations")
        pairs = [(self.by_id[c["item_id"]]["reference"], c["backtranslation"]) for c in todo]
        scores = [{"lexical_f1": cmp.lexical_f1(a, b), "hedging": cmp.hedging(b)} for a, b in pairs]
        if mcfg.get("nli"):
            for s, x in zip(scores, cmp.nli_scores(pairs, **({"model": mcfg["nli_model"]} if mcfg.get("nli_model") else {}))):
                s.update(x)
        if mcfg.get("embed"):
            for s, x in zip(scores, cmp.embed_scores(pairs)):
                s.update(x)
        if mcfg.get("judge") and "judge" in self.cfg["models"]:
            rows = [{"reference": a, "candidate": b, "slots": slots(self.by_id[c["item_id"]], self.env)} for (a, b), c in zip(pairs, todo)]
            outs = self.llm("judge").generate(cmp.judge_prompts(rows), max_new_tokens=600)
            for s, o, r in zip(scores, outs, rows):
                s.update(cmp.parse_judgment(o, list(r["slots"])))
                s["judge_raw"] = o
            self.release("judge")
        for c, s in zip(todo, scores):
            c["scores"] = s
            self.save(c)

    # ------------------------------------------------------------ stage: report
    def stage_report(self):
        from .report import write_report
        write_report(self)


def _count(xs):
    out = {}
    for x in xs:
        out[x] = out.get(x, 0) + 1
    return out


STAGES = ["formalise", "backtranslate", "compare", "report"]


def run(cfg, stages=None, root=None, responders=None):
    r = Run(cfg, root=root, responders=responders)
    for s in stages or STAGES:
        r.log(f"=== stage {s}")
        getattr(r, f"stage_{s}")()
    return r
