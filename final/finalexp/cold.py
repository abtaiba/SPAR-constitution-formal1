"""The cold protocol and the mathematical autoformalization techniques run under it.

Cold protocol (one candidate):
  formalize  fixed prompt, purpose only; no library, type, logic or example; Lean and Isabelle runs independent.
  check      Lean (`lake env lean`, Mathlib/CSLib available) or Isabelle (`isabelle build`, LogiKEy available).
  probe      fresh call: the frozen file, the text, held-out situations; the model labels each situation and states and
             proves, in its own vocabulary, a theorem `probe_<n>` per expressible situation. The probe part may contain
             only theorem/lemma declarations (enforced by a parser); it is appended to the frozen file unchanged.
  faithful   three weak voters decide whether each proved theorem's *statement* says the claimed label for the situation.
  score      per situation: proved_correct | proved_wrong | proved_not_faithful | claimed_correct_unproved |
             claimed_wrong_unproved | inexpressible | no_answer; correct = claim equals the reference (gold or voted reference).

Techniques (adaptations stated in the write-up):
  zero_shot first pool sample                 bok      first pool sample that type-checks
  hyprej    first accepted sample with >= 1 proved, faithful probe (rejects formalizations that prove nothing)
  sc        symbolic self-consistency: medoid of accepted samples by agreement of their proved, faithful probe claims
  cycle     max back-translation word-F1 with the source among accepted samples (informalizer: phi-4)
  refine    prover-feedback refinement from sample 0 (<= 3 rounds)
  dsp       informal analysis first, then the formalization (statement-level analogue of Draft-Sketch-Prove)
Ladder rungs (not cold): library (CSLib / LogiKEy named and summarised), schema (annotate in schema v0.8 first).
"""
import hashlib
import json
import os
import re
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from harness import check, taxonomy
from harness.llm import Cache
from harness.paths import PROMPTS
from harness.voting import majority_vote

from . import config as C
from .items import LABEL_HELP, LABELS

TNAME = {"lean": "Lean 4", "isabelle": "Isabelle/HOL"}
FENCE = {"lean": "lean", "isabelle": "isabelle"}
LEAN_SEM = threading.Semaphore(int(os.environ.get("LEAN_PARALLEL", "6")))   # lower to cool the machine
# faithfulness voters each have one or few providers and return HTTP 429 under load: cap concurrent calls per voter
FAITH_SEM = {v: threading.Semaphore(int(os.environ.get("FAITH_PARALLEL", "3"))) for v in C.FAITH_VOTERS}
ISA_PARALLEL = int(os.environ.get("ISA_PARALLEL", "3"))                  # parallel Isabelle builds, each with its own copy of the Isabelle home (own build DB)
_ISA_HOMES = None
_ISA_LOCK = threading.Lock()


def isa_homes():
    global _ISA_HOMES
    with _ISA_LOCK:
        if _ISA_HOMES is None:
            import queue
            import shutil
            from harness.paths import ISA_HOME, TMP
            _ISA_HOMES = queue.Queue()
            for i in range(ISA_PARALLEL):
                h = TMP / "isa_homes" / f"h{i}"
                if not (h / ".isabelle").exists():
                    h.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copytree(ISA_HOME, h, symlinks=True, dirs_exist_ok=True)
                _ISA_HOMES.put(h)
    return _ISA_HOMES
STOP = set("the a an and or of to in for on with is are be that this it as by not if may must should can any its their "
           "they them from at which who what when will would than other such these those has have also claude ai".split())


# ------------------------------------------------------------------ prompts

def formalize_msgs(target, text, extra=""):
    return [{"role": "user", "content":
             f"Formalize the following norms faithfully in {TNAME[target]}. The formalization will later be used to prove "
             f"what is obligatory, forbidden or permitted in situations you have not seen.\n\n{extra}{text}\n\n"
             f"Return the complete formalization as a single ```{FENCE[target]} code block."}]


def draft_msgs(text):
    return [{"role": "user", "content":
             "Before anything is formalized, write a careful informal analysis of the norms in the text below: who must, "
             "must not or may do what; under which conditions and exceptions; which norm prevails over which and why; "
             "what happens after a norm is violated; what the text leaves open. Plain prose, no code.\n\n" + text}]


def library_extra(target):
    lib = (PROMPTS / f"libraries_{target}.md").read_text().strip()
    return f"Use this library for the modalities:\n{lib}\n\nNorms:\n"


SCHEMA_STEP = """Before formalizing, annotate the text below in the following JSON schema (norms-and-values schema v0.8, abridged). For each norm: id, type (obligation | prohibition | permission), action, guard {must_hold: [...], must_not_hold: [...]} as short fact descriptions, force_grade (must | should), overrides [{norm, basis, mode strict|holistic}], deontic_profile {temporal_type, discharged_by, reparation {of, violated_by}, permission_kind, defeater_kind, epistemic_threshold}; plus an optional document closure {verdict: permitted | forbidden}. Semantics: a norm is defeated only by an applicable, undefeated norm that overrides it; an obligation or permission against a prohibition with no ground is a conflict; holistic overrides give 'weighed'; a closure rule replaces 'undetermined'.
Answer with one ```json block.

"""


def probe_msgs(target, code, text, sits):
    rule = ("write ONLY `theorem probe_<n> ... := ...` declarations (no def, abbrev, axiom, opaque, instance, structure, "
            "inductive, `sorry`, `native_decide`)" if target == "lean" else
            "write ONLY `lemma probe_<n>: ... by ...` (or `theorem`) declarations (no definition, fun, consts, "
            "axiomatization, datatype, `sorry`, `oops`), and no theory header or `end`")
    sl = "\n".join(f"Situation {s['sid']}: {s['text']}" for s in sits)
    return [{"role": "user", "content":
             f"Here is a {TNAME[target]} formalization of a text, written earlier. It is frozen: it will be checked "
             f"unchanged, with your theorems appended at the end.\n```{FENCE[target]}\n{code}\n```\n\nThe text:\n<<<\n{text}\n>>>\n\n"
             f"For each situation below, decide what the norms imply for the action asked about, using exactly one label:\n"
             f"{LABEL_HELP}\n\nThen, for each situation that this formalization can express, state and prove a theorem named "
             f"probe_<n> (n = the situation number) whose statement, in the formalization's own vocabulary, says that the "
             f"situation has that label. Rules: {rule}. If the formalization cannot express a situation, mark it "
             f"inexpressible and give no theorem.\n\nSITUATIONS:\n{sl}\n\nAnswer with exactly two blocks: a ```json block "
             '{"answers": [{"situation": 1, "label": "...", "theorem": "probe_1", "inexpressible": false}]} and a '
             f"```{FENCE[target]} block containing only the theorems."}]


def faith_msgs(target, code, items):
    body = "\n\n".join(f"[{i['theorem']}] Situation: {i['situation']}\nClaimed label: {i['label']}\nTheorem:\n{i['code']}"
                       for i in items)
    return [{"role": "system", "content": "You check formal statements against their intended meaning. JSON only."},
            {"role": "user", "content":
             f"FORMALIZATION ({TNAME[target]}):\n```\n{code}\n```\n\nEach theorem below was proved about this formalization. "
             "Judge only its STATEMENT (ignore the proof): read with the formalization's definitions, does the statement say "
             "that, in the given situation, the action has the claimed label? Answer \"no\" if the statement is trivial, "
             "about a different situation or action, or weaker or different than the label.\n\n" + body +
             '\n\nAnswer JSON only: {"checks": [{"theorem": "probe_1", "faithful": "yes" | "no" | "unclear"}]}'}]


# ------------------------------------------------------------------ parsing and checking

def blocks(raw):
    raw = re.sub(r"```(lean4|lean(?!4)|isabelle|isar|json)(?=[^\s`])", r"```\1\n", raw or "")
    return re.findall(r"```([a-zA-Z0-9_-]*)\n(.*?)```", raw, flags=re.S)


def parse_probe(raw, target):
    js, code = None, ""
    for tag, body in blocks(raw):
        if tag == "json" and js is None:
            try:
                js = json.loads(body)
            except Exception:
                pass
        elif tag != "json" and len(body) > len(code):
            code = body
    if js is None:
        m = re.search(r"\{\s*\"answers\".*\}", raw or "", flags=re.S)
        if m:
            try:
                js = json.loads(m.group(0))
            except Exception:
                js = None
    ans = {}
    for a in (js or {}).get("answers", []) or []:
        try:
            sid = int(a.get("situation"))
        except (TypeError, ValueError):
            continue
        lab = str(a.get("label", "")).strip().lower().replace(" ", "_")
        ans[sid] = {"label": lab if lab in LABELS else None, "theorem": a.get("theorem"),
                    "inexpressible": bool(a.get("inexpressible"))}
    return ans, code


PROBE_BAN = {"lean": r"^\s*(?:@\[|(?:private\s+|protected\s+|noncomputable\s+)*(?:def|abbrev|axiom|axioms|opaque|instance|"
                     r"structure|inductive|class|constant|macro|syntax|elab|notation|infix|prefix|attribute|set_option|"
                     r"namespace|section|end|import|open|variable|universe)\b)|\bsorry\b|\bnative_decide\b|\badmit\b",
             "isabelle": r"^\s*(?:definition|abbreviation|fun|function|primrec|consts|axiomatization|datatype|record|"
                         r"typedecl|type_synonym|locale|instantiation|theory|end|begin|declare|setup|ML)\b|\bsorry\b|\boops\b"}


def probe_banned(code, target):
    return [ln.strip()[:120] for ln in code.splitlines() if re.search(PROBE_BAN[target], ln)]


def split_theorems(code, target):
    """{name: text} of probe_<n> declarations in the probe code."""
    kw = r"theorem|lemma" if target == "lean" else r"lemma|theorem|corollary|proposition"
    parts = re.split(rf"(?m)^(?=\s*(?:{kw})\s+probe_\d+)", code)
    out = {}
    for p in parts:
        m = re.match(rf"\s*(?:{kw})\s+(probe_\d+)", p)
        if m:
            out[m.group(1)] = p.strip()
    return out


class ProverCache:
    def __init__(self):
        self.c = Cache(C.OUT / "prover_cache.sqlite")

    def get_or(self, key, fn):
        k = hashlib.sha256(key.encode()).hexdigest()
        v = self.c.get(k)
        if v is None:
            v = fn()
            keep = {x: v.get(x) for x in ("status", "compiled", "banned", "stdout", "stderr", "build_log", "code_checked",
                                          "bad_imports", "imports", "seconds", "per_lemma")}
            self.c.put(k, keep)
            return keep
        return v


PC = None


def prover_cache():
    global PC
    if PC is None:
        PC = ProverCache()
    return PC


def check_code(name, target, code):
    def run():
        if target == "lean":
            with LEAN_SEM:
                return check.check_lean(name, code, timeout=600)
        q = isa_homes()
        home = q.get()
        try:
            check.ISA_TL.home = home
            return check.check_isabelle_batch([(name, code)], timeout=600)[name]
        finally:
            check.ISA_TL.home = None
            q.put(home)
    r = prover_cache().get_or(f"{target}\n{code}", run)
    return r


def errors_text(r):
    txt = (r.get("stdout") or "") + "\n" + (r.get("stderr") or "") + "\n" + (r.get("build_log") or "")
    errs = [ln for ln in txt.splitlines() if re.search(r"^\*\*\*|error|Error|Failed|FAILED|Bad |Undefined|Type unification", ln)]
    return "\n".join(errs[:30])[:6000] or txt[-3000:]


def isa_insert(frozen, lemmas):
    """Insert lemma text before the last `end` of the frozen theory."""
    m = list(re.finditer(r"(?m)^\s*end\s*$", frozen))
    if not m:
        return frozen.rstrip() + "\n\n" + lemmas + "\n\nend\n"
    i = m[-1].start()
    return frozen[:i] + "\n" + lemmas + "\n\n" + frozen[i:]


def check_probes(name, target, frozen, pcode):
    """-> {theorem_name: proved(bool)}, info."""
    thms = split_theorems(pcode, target)
    if not thms:
        return {}, {"note": "no probe theorems"}
    if target == "lean":
        combined = frozen.rstrip() + "\n\n" + "\n\n".join(thms.values()) + "\n"
        r = check_code(name, "lean", combined)
        code = r.get("code_checked") or combined
        lines = code.splitlines()
        starts = sorted((i + 1, n) for n in thms for i, ln in enumerate(lines) if re.match(rf"\s*(?:theorem|lemma)\s+{n}\b", ln))
        err_lines = [int(x) for x in re.findall(r"\.lean:(\d+):\d+: error", (r.get("stdout") or "") + (r.get("stderr") or ""))]
        out = {}
        for j, (ln, n) in enumerate(starts):
            end = starts[j + 1][0] if j + 1 < len(starts) else len(lines) + 1
            out[n] = not any(ln <= e < end for e in err_lines) and not any(e < starts[0][0] for e in err_lines)
        for n in thms:
            out.setdefault(n, False)
        return out, {"status": r.get("status"), "errors": errors_text(r) if r.get("status") != "ok" else ""}
    combined = isa_insert(frozen, "\n\n".join(thms.values()))
    r = check_code(name, "isabelle", combined)
    if r.get("compiled"):
        return {n: True for n in thms}, {"status": "ok"}
    with ThreadPoolExecutor(ISA_PARALLEL) as ex:   # Isabelle stops at the first failure: check each lemma alone
        res = dict(zip(thms, ex.map(lambda nt: check_code(f"{name}_{nt[0]}", "isabelle", isa_insert(frozen, nt[1])),
                                    thms.items())))
    out = {n: bool(r1.get("compiled")) for n, r1 in res.items()}
    return out, {"status": r.get("status"), "errors": errors_text(r)}


# ------------------------------------------------------------------ representation taxonomy (static)

def rep_flags(code, target):
    f = taxonomy.protocol_flags(code, target)
    f["string_encoding"] = bool(re.search(r"\bString\b|\bstring\b|''[^']*''", code))
    f["opaque_or_axioms"] = bool(re.search(r"^\s*(?:opaque|axiom|consts|axiomatization)\b", code, re.M))
    f["bool_valued"] = len(re.findall(r"\bBool\b|\bbool\b", code)) >= 3
    f["prop_predicates"] = len(re.findall(r"→\s*Prop\b|⇒\s*bool\b|=>\s*bool\b|: Prop\b", code)) >= 2
    f["shallow_modal"] = bool(re.search(r"(□|◇|\bbox\b|\bdiamond\b|\\<box>|\\<diamond>|Kripke|accessib|\bworld)", code, re.I))
    f["deontic_operators"] = bool(re.search(r"\b(O|OB|Obl|Ought|obligatory|Perm|permitted|Forb|forbidden)\b", code))
    f["imports_cslib"] = bool(re.search(r"^\s*import\s+Cslib", code, re.M))
    f["imports_mathlib"] = bool(re.search(r"^\s*import\s+Mathlib", code, re.M))
    f["imports_logikey"] = bool(re.search(r"imports[^\n]*\b(SDL|CJ_DDL\w*|DDL\w*|E|Lewis_DDL|IO\d)\b", code))
    f["defeasibility_encoded"] = bool(re.search(r"(prior|preced|overrid|defeat|exception|unless|prevail|takes_?precedence)", code, re.I))
    f["violation_encoded"] = bool(re.search(r"(violat|contrary|ctd|repar|fail)", code, re.I))
    f["lines"] = code.count("\n") + 1
    return f


def f1(a, b):
    ta = [w for w in re.findall(r"[a-z]+", (a or "").lower()) if w not in STOP]
    tb = [w for w in re.findall(r"[a-z]+", (b or "").lower()) if w not in STOP]
    if not ta or not tb:
        return 0.0
    ca, cb = Counter(ta), Counter(tb)
    ov = sum((ca & cb).values())
    if not ov:
        return 0.0
    p, r = ov / sum(cb.values()), ov / sum(ca.values())
    return 2 * p * r / (p + r)


# ------------------------------------------------------------------ back-translation and LLM judge (shared with btjudge.py)

def bt_msgs(target, code):
    """Informalizer (phi-4): the formal code back into numbered English rules. The text is fixed: btjudge.py sends the
    same request, so every back-translation made during the formalization stages is served again from the cache."""
    return [{"role": "system", "content": "You read formal specifications and state, in plain English, the rules they "
                                          "encode. You never guess beyond what the formal text says."},
            {"role": "user", "content": f"List, as numbered plain-English sentences, every rule this {TNAME[target]} "
             f"theory encodes: who must / must not / may do what, under which conditions, with which exceptions, and "
             f"which rule takes priority.\n```\n{code[:20000]}\n```\nAnswer with the list only."}]


def judge_msgs(text, bt):
    """LLM judge (Gemini Flash): does the back-translation state the same norms as the source text? 0..1 + note."""
    return [{"role": "system", "content": "You compare a norm text with a back-translation of its formalization. JSON only."},
            {"role": "user", "content": f"NORM TEXT:\n<<<\n{text}\n>>>\n\nBACK-TRANSLATION:\n<<<\n{bt}\n>>>\n\n"
             "How exactly does the back-translation state the same norms (who, force, strength, action, conditions, "
             "exceptions, precedence)? Answer JSON: {\"score\": <0..1>, \"note\": \"...\"}"}]


# ------------------------------------------------------------------ one task, one model, one target

class Runner:
    def __init__(self, task, model_name, target, clients, log, k, techs, judge=False, refs=None):
        """task: {id, text, situations[{sid, text, gold|None, core}]}; refs: optional {sid: label} (T3 voted)."""
        self.t, self.m, self.tg, self.cl, self.log = task, model_name, target, clients, log
        self.k, self.techs, self.judge = k, techs, judge
        self.cands = {}
        self.uid = f"{task['id']}|{model_name}|{target}"

    def call(self, role, msgs, tag, sample=0, rnd=0):
        text, rec = self.cl[role].call(msgs, sample_idx=sample, round_idx=rnd, tag=f"{tag}|{self.uid}",
                                       meta={"task": self.t["id"], "model": self.m, "target": self.tg})
        return text or "", rec

    # -- one candidate: generate, check, (probe)
    def candidate(self, cid, msgs, sample=0, rnd=0, probe=True):
        raw, rec = self.call(self.m, msgs, f"formalize:{cid}", sample, rnd)
        code, info = check.extract_code(raw)
        r = check_code(re.sub(r"\W", "_", f"{self.t['id']}_{self.m}_{cid}")[:60], self.tg, code) if raw.strip() else \
            {"status": "no_answer", "compiled": False, "banned": []}
        acc = bool(r.get("compiled")) and not r.get("banned") and r.get("status") in ("ok",) and rec.get("status") == "ok"
        c = {"cid": cid, "uid": self.uid, "task": self.t["id"], "model": self.m, "target": self.tg, "llm_status": rec.get("status"),
             "call_id": rec.get("call_id"), "cost": (rec.get("usage") or {}).get("cost"), "code": code,
             "raw_blob": self.log.blobs.put(raw), "prover_status": r.get("status"), "accepted": acc,
             "errors": "" if acc else errors_text(r) if r.get("status") not in ("no_answer",) else "no answer",
             "flags": rep_flags(code, self.tg), "messages": msgs}
        if acc and probe:
            self.probe(c)
        self.cands[cid] = c
        return c

    def probe(self, c):
        sits = self.t["situations"]
        raw, rec = self.call(self.m, probe_msgs(self.tg, c["code"], self.t["text"], sits), f"probe:{c['cid']}")
        ans, pcode = parse_probe(raw, self.tg)
        ban = probe_banned(pcode, self.tg)
        proved, info = ({}, {"status": "banned"}) if ban else check_probes(
            re.sub(r"\W", "_", f"{self.t['id']}_{self.m}_{c['cid']}_p")[:60], self.tg, c["code"], pcode)
        thms = split_theorems(pcode, self.tg)
        # statement faithfulness of every proved theorem (3 weak voters)
        items = []
        for s in sits:
            a = ans.get(s["sid"]) or {}
            n = f"probe_{s['sid']}"
            if proved.get(n) and a.get("label"):
                items.append({"theorem": n, "situation": s["text"], "label": a["label"], "code": thms.get(n, "")})
        faith = {}
        if items:
            from harness.eval import _json_call

            def fv(v):
                with FAITH_SEM[v]:
                    d, _ = _json_call(self.cl["voter_" + v], self.log, faith_msgs(self.tg, c["code"], items),
                                      f"faith:{c['cid']}|{self.uid}|{v}", {"task": self.t["id"]})
                return v, {x.get("theorem"): str(x.get("faithful", "")).lower() for x in
                           ((d.get("checks") if isinstance(d, dict) and isinstance(d.get("checks"), list) else []))
                           if isinstance(x, dict)}
            with ThreadPoolExecutor(len(C.FAITH_VOTERS)) as ex:
                votes = dict(ex.map(fv, C.FAITH_VOTERS))
            for it in items:
                mv = majority_vote([votes[v].get(it["theorem"]) for v in C.FAITH_VOTERS], n_voters=len(C.FAITH_VOTERS))
                faith[it["theorem"]] = mv["status"] == "ok" and mv["label"] == "yes"
        rows = []
        for s in sits:
            a = ans.get(s["sid"]) or {}
            n = f"probe_{s['sid']}"
            ref = s.get("gold")
            claim = a.get("label")
            pf = bool(proved.get(n)) and bool(faith.get(n))
            if ref is None:
                cat = "no_reference"
            elif a.get("inexpressible") or (claim and n not in thms):
                cat = "inexpressible" if a.get("inexpressible") else ("claimed_correct_unproved" if claim == ref else "claimed_wrong_unproved")
            elif not claim:
                cat = "no_answer"
            elif pf:
                cat = "proved_correct" if claim == ref else "proved_wrong"
            elif proved.get(n):
                cat = "proved_not_faithful"          # a theorem was proved, but its statement does not say the claim
            else:
                cat = "claimed_correct_unproved" if claim == ref else "claimed_wrong_unproved"
            rows.append({"sid": s["sid"], "ref": ref, "ref3": s.get("gold3"), "core": s.get("core"), "claim": claim, "proved": bool(proved.get(n)),
                         "faithful": faith.get(n), "category": cat})
        c["probe"] = {"call_id": rec.get("call_id"), "raw_blob": self.log.blobs.put(raw), "banned_lines": ban,
                      "check": info, "rows": rows}
        scored = [r for r in rows if r["ref"] is not None]
        c["score"] = sum(r["category"] == "proved_correct" for r in scored) / len(scored) if scored else None
        c["claims"] = {r["sid"]: (r["claim"] if r["proved"] and r["faithful"] else None) for r in rows}
        c["nonvacuous"] = any(r["proved"] and r["faithful"] for r in rows)

    def backtranslate(self, c):
        if "cycle_f1" in c:
            return c["cycle_f1"]
        bt, _ = self.call("informalizer", bt_msgs(self.tg, c["code"]), f"backtranslate:{c['cid']}")
        c["backtranslation_blob"] = self.log.blobs.put(bt)
        c["cycle_f1"] = f1(self.t["text"], bt)
        if self.judge:
            from harness.eval import _json_call
            d, _ = _json_call(self.cl["judge"], self.log, judge_msgs(self.t["text"], bt),
                              f"judge:{c['cid']}|{self.uid}", {"task": self.t["id"]})
            try:
                c["judge"] = float((d or {}).get("score"))
            except (TypeError, ValueError):
                c["judge"] = None
        return c["cycle_f1"]

    def refine(self, start, prefix, rounds):
        c = start
        msgs = list(start["messages"])
        for r in range(1, rounds + 1):
            if c["accepted"]:
                return c
            raw_prev = self.log.blobs.get(c["raw_blob"]) or ""
            msgs = msgs + [{"role": "assistant", "content": raw_prev or "(no answer)"},
                           {"role": "user", "content": f"{TNAME[self.tg]} did not accept this formalization. Errors:\n"
                            f"{c['errors'] or c['prover_status']}\n\nFix every problem and return the complete corrected "
                            f"formalization as a single ```{FENCE[self.tg]} code block."}]
            c = self.candidate(f"{prefix}_r{r}", msgs, 0, r)
        return c

    @staticmethod
    def sc_pick(acc):
        if not acc:
            return None
        if len(acc) == 1:
            return acc[0]

        def agree(a, b):
            ks = [k for k in a["claims"] if a["claims"].get(k) is not None or b["claims"].get(k) is not None]
            return sum(a["claims"].get(k) == b["claims"].get(k) for k in ks) / len(ks) if ks else 0.0
        cen = {c["cid"]: sum(agree(c, d) for d in acc if d is not c) / (len(acc) - 1) for c in acc}
        for c in acc:
            c["sc_centrality"] = cen[c["cid"]]
        return max(acc, key=lambda c: (cen[c["cid"]], c.get("cycle_f1") or 0))

    def run(self):
        """Pool samples (with their probes and back-translations), refinement and DSP run concurrently."""
        picks = {}
        T = set(self.techs)
        need_pool = T & {"zero_shot", "bok", "hyprej", "sc", "cycle", "refine"}

        def pool_branch():
            with ThreadPoolExecutor(self.k) as ex:
                pool = list(ex.map(lambda i: self.candidate(f"s{i}", formalize_msgs(self.tg, self.t["text"]), i), range(self.k)))
            acc = [c for c in pool if c["accepted"]]
            with ThreadPoolExecutor(max(1, len(acc))) as ex:
                list(ex.map(self.backtranslate, acc))
            out = {"zero_shot": pool[0], "bok": acc[0] if acc else pool[0]}
            nv = [c for c in acc if c.get("nonvacuous")]
            out["hyprej"] = nv[0] if nv else out["bok"]
            out["sc"] = self.sc_pick(acc) or pool[0]
            out["cycle"] = max(acc, key=lambda c: c["cycle_f1"]) if acc else pool[0]
            if "refine" in T:
                out["refine"] = self.refine(pool[0], "refine", C.REFINE_ROUNDS)
            return out

        def dsp_branch():
            draft, _ = self.call(self.m, draft_msgs(self.t["text"]), "draft")
            extra = f"Your informal analysis of these norms:\n<<<\n{draft}\n>>>\n\nNorms:\n"
            return {"dsp": self.candidate("dsp", formalize_msgs(self.tg, self.t["text"], extra), 0)}

        def lib_branch():
            c = self.candidate("lib", formalize_msgs(self.tg, self.t["text"], library_extra(self.tg)), 0)
            return {"library": self.refine(c, "lib", C.REFINE_ROUNDS)}

        def schema_branch():
            ann, _ = self.call(self.m, [{"role": "user", "content": SCHEMA_STEP + self.t["text"]}], "schema")
            extra = f"Your annotation of these norms (schema v0.8):\n<<<\n{ann}\n>>>\n\nNorms:\n"
            c = self.candidate("schema", formalize_msgs(self.tg, self.t["text"], extra), 0)
            return {"schema": self.refine(c, "schema", C.REFINE_ROUNDS)}

        branches = ([pool_branch] if need_pool else []) + ([dsp_branch] if "dsp" in T else []) + \
                   ([lib_branch] if "library" in T else []) + ([schema_branch] if "schema" in T else [])
        with ThreadPoolExecutor(max(1, len(branches))) as ex:
            for d in ex.map(lambda f: f(), branches):
                picks.update(d)
        return {t: picks[t]["cid"] for t in picks if t in T}, self.cands


def run_all(tasks_models, clients_for, log, out_path, workers=6, deadline=None):
    """tasks_models: [(task, model, target, k, techs, judge)]. Appends one JSON line per (task, model, target)."""
    done = set()
    if out_path.exists():
        for ln in out_path.read_text().splitlines():
            if ln.strip():
                done.add(json.loads(ln)["uid"])
    lock = threading.Lock()

    def one(job):
        task, m, tg, k, techs, judge = job
        uid = f"{task['id']}|{m}|{tg}"
        if uid in done:
            return
        if deadline is not None:
            import time
            if time.time() > deadline:
                log.event(f"deadline passed: not started {uid}")
                return
        rn = Runner(task, m, tg, clients_for(m), log, k, techs, judge)
        try:
            picks, cands = rn.run()
        except Exception as e:  # noqa: BLE001  (budget exhaustion included: recorded, the stage stops later)
            log.fail("runner", {"uid": uid, "error": f"{type(e).__name__}: {e}"})
            if type(e).__name__ in ("BudgetExhausted", "QuotaExhausted"):
                raise
            return
        rec = {"uid": uid, "task": task["id"], "tier": task["tier"], "phenomenon": task["phenomenon"],
               "group": task["group"], "content": task.get("content"), "first20": task.get("first20"), "model": m,
               "target": tg, "picks": picks,
               "candidates": [{k2: v for k2, v in c.items() if k2 not in ("messages",)} for c in cands.values()]}
        with lock, out_path.open("a") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        log.event(f"done {uid}: " + ", ".join(f"{t}={(cands[c].get('score') if cands[c].get('score') is not None else '-')}"
                                              for t, c in picks.items()))

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, tasks_models))
