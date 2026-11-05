"""Experiment 2: a dataset with contradiction labels, plus the round trip, each document kept fully separate.

    cd harness
    .venv/bin/python contradiction_dataset.py --run exp2 --fresh      # asks for the OpenRouter key (hidden input)

Steps (each document has its own workspace under runs/<run>/<cc|ms>/):

  1-3  vocabulary, slice, extraction    small_experiment.py steps 1-3, unchanged
  4    values      one model pass per document reads the triage's value sentences (V) and the encoded rules, and adds
                   values (with stated rankings) and norm -> value links to the dataset
  5    conflicts   every pair of regulative norms on the same action with opposite force: obligation vs prohibition
                   is a conflict, permission vs prohibition a tension. Z3 looks for a coherent state, over the
                   document's vocabulary, in which both guards hold for the same ground action. Each one found is
                   certified in Isabelle with the prelude's shallowly embedded operators (`conflicting`, or
                   `permitted` and `forbidden`) and the Z3 witness state. A pair with an override between them is
                   reported as resolved. -> conflicts.json, and a `conflicts` list in the dataset
  6    items       oracle check in Lean and Isabelle; rules that take part in a conflict are chosen first, then the
                   rest spread through the slice, up to --items
  7    round trip  small_experiment.py steps 5-6: formalize, check, back-translate, LLM judge vs the original sentence
  8    collect     runs/<run>/results.json, read by report_experiment2.py

Every model response is cached, so re-running continues where it stopped (--from-step skips finished steps).
"""
import argparse
import collections
import csv
import getpass
import itertools
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HARNESS = Path(__file__).resolve().parent
sys.path.insert(0, str(HARNESS))
from rtform import paths  # noqa: E402
from rtform.env import args_of, closure, name_of, record_atoms  # noqa: E402
from small_experiment import DOCS, Runner, oracle_check, spread, write_jsonl  # noqa: E402
from check_environment import atoms_of  # noqa: E402

PY = sys.executable
REGULATIVE = ("obligation", "prohibition", "permission")
SYMBOL = re.compile(r"^[a-z][a-z0-9_]*$")


def read_jsonl(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def dataset_path(run, t):
    return run.ws(t) / "dataset" / "out" / f"{DOCS[t][1]}_v06.json"


# ---------------------------------------------------------------- step 4: values

def extract_values(run, t, cfg):
    """Add values and norm -> value links to the document's dataset, from its V sentences."""
    from rtform.models import Cache, make_llm
    from rtform.prompts import extract_json, render
    out = run.ws(t) / "dataset" / "out"
    sents = {s["sid"]: s for s in read_jsonl(run.ws(t) / "dataset" / "sentences.jsonl")}
    vsids = [x["sid"] for x in read_jsonl(out / "triage.jsonl") if x["label"] == "V"]
    data = json.loads(dataset_path(run, t).read_text())
    rules = [n for n in data["norms"] if n["type"] in REGULATIVE]
    if not vsids:
        print(f"  {t}: no value sentences")
        return
    llm = make_llm(cfg["model"], cache=Cache(out / "values_cache.sqlite"))
    msgs = render("values", doc_title=DOCS[t][0].replace("_", " "),
                  sentences="\n".join(f"{s}: {sents[s]['text']}" for s in vsids),
                  rules="\n".join(f"{n['id']} [{n['type']}]: {n['standalone']}" for n in rules) or "(none)")
    ans = extract_json(llm.generate([msgs], max_new_tokens=cfg.get("max_new_tokens", 3000))[0]) or {}

    values, ids = [], {}
    for v in ans.get("values", []):
        sids = [s for s in v.get("sentences", []) if s in sents]
        name = re.sub(r"[^a-z0-9_]", "_", str(v.get("name", "")).lower()).strip("_")
        if not sids or not SYMBOL.match(name or "-"):
            continue
        vid = f"V{len(values) + 1}"
        ids[v.get("id")] = vid
        first = sents[sids[0]]
        values.append({"id": vid, "name": name, "description": str(v.get("description", "")), "basis": "stated",
                       "arity": "monadic", "source_span": {"verbatim_text": first["raw"],
                                                           "section_path": first["section_path"]},
                       "ranked_above": v.get("ranked_above", []), "_sentences": sids})
    for v in values:  # keep only rankings between values that survived, with the schema's fields
        v["ranked_above"] = [{"value": ids[r["value"]], "kind": r.get("kind") if r.get("kind") in ("strict", "holistic") else "holistic",
                              **({"cue": r["cue"]} if r.get("cue") else {})}
                             for r in v["ranked_above"] if isinstance(r, dict) and r.get("value") in ids]
    by_id = {n["id"]: n for n in data["norms"]}
    links = 0
    for l in ans.get("links", []):
        n, vid = by_id.get(l.get("norm")), ids.get(l.get("value"))
        if n is None or vid is None or l.get("relation") not in ("promotes", "protects", "trades_off"):
            continue
        if all(x["value"] != vid for x in n["values"]):
            n["values"].append({"value": vid, "relation": l["relation"], "basis": "inferred"})
            links += 1
    (out / "values_sidecar.json").write_text(json.dumps({v["id"]: v.pop("_sentences") for v in values}, indent=1))
    data["values"] = values
    dataset_path(run, t).write_text(json.dumps(data, indent=1, ensure_ascii=False))
    print(f"  {t}: {len(vsids)} value sentences -> {len(values)} values, "
          f"{sum(len(v['ranked_above']) for v in values)} rankings, {links} links to {len(rules)} rules")


# ---------------------------------------------------------------- step 5: conflicts

def bind(args, ground):
    """Variable binding that makes the action's arguments equal the ground tuple, or None."""
    b = {}
    for a, c in zip(args, ground):
        if a[:1].isupper():
            if b.setdefault(a, c) != c:
                return None
        elif a != c:
            return None
    return b


def invariants(env, fnames):
    """The vocabulary's state constraints that only use facts in fnames."""
    return [c["formula"] for c in env.get("state_constraints", [])
            if {name_of(x) for x in atoms_of(c["formula"])} <= set(fnames)]


def joint_witness(env, a, b):
    """A minimal valuation and ground action in which the unfoldings, the invariants and both guards hold, or None.
    Minimal: every fact true in it is needed (setting any one of them false makes the constraints unsatisfiable)."""
    import z3
    from rtform.oracle import (coherence_formulas, consts_of, free_vars, ground_atoms_of_fact, guard_formula, subst,
                               to_z3, wrap_exists)
    act = name_of(a["action"])
    fnames = closure(env, {name_of(x) for r in (a, b) for x in record_atoms(r)[0]})
    guards = []
    for r in (a, b):
        g = guard_formula(r)
        guards.append(wrap_exists(env, g, free_vars(g) - {x for x in args_of(r["action"]) if x[:1].isupper()}))
    background = coherence_formulas(env, fnames) + invariants(env, fnames)
    for t in itertools.product(*[consts_of(env, s) for s in env["actions"][act]["params"]]):
        ba, bb = bind(args_of(a["action"]), t), bind(args_of(b["action"]), t)
        if ba is None or bb is None:
            continue
        atoms, s = {}, z3.Solver()
        for f in background + [subst(guards[0], ba), subst(guards[1], bb)]:
            s.add(to_z3(env, f, atoms))
        if s.check() != z3.sat:
            continue
        ground = [ga for n in sorted(fnames) for ga in ground_atoms_of_fact(env, n)]
        for ga in ground:  # all atoms default to false; then turn off every true atom that is not needed
            atoms.setdefault(ga, z3.Bool(ga))
        m = s.model()
        for ga in [g for g in ground if z3.is_true(m.eval(atoms[g], model_completion=True))]:
            s.push()
            s.add(z3.Not(atoms[ga]))
            if s.check() != z3.sat:
                s.pop()
        s.check()
        m = s.model()
        val = {ga: bool(z3.is_true(m.eval(atoms[ga], model_completion=True))) for ga in ground}
        return {"valuation": val, "ground": list(t), "binds": [ba, bb], "fnames": sorted(fnames), "guards": guards,
                "invariants": invariants(env, fnames)}
    return None


def isa_certificate(env, a, b, kind, w, prefix):
    """An Isabelle theory proving that the witness state is coherent and that both norms are live in it."""
    from rtform.oracle import isa_action_term, isa_const, isa_formula, isa_prologue, isa_state_literal, isa_var
    act = name_of(a["action"])
    out, defs = isa_prologue(env, w["fnames"], {act})
    names, terms = [], []
    for r, g, bd in zip((a, b), w["guards"], w["binds"]):
        nm = f"{prefix}_{r['id'].lower()}"
        asorts = dict(zip(args_of(r["action"]), env["actions"][act]["params"]))
        avars = list(dict.fromkeys(x for x in args_of(r["action"]) if x[:1].isupper()))
        sig = " \\<Rightarrow> ".join([asorts[v] for v in avars] + ["(state, action) norm"])
        due = "".join(x.capitalize() for x in r["due"]["when"].split("_"))
        out.append(f"definition {nm} :: \"{sig}\" where\n"
                   f"  \"{' '.join([nm] + [isa_var(v) for v in avars])} = \\<lparr> force = {r['type'].capitalize()}, "
                   f"action = {isa_action_term(env, r['action'])},\n"
                   f"      guard = (\\<lambda>s. {isa_formula(env, g)}), due = {due} \\<rparr>\"\n")
        names.append(nm)
        terms.append(f"({nm}" + "".join(f" {isa_const(bd[v])}" for v in avars) + ")")
    ground = act if not w["ground"] else f"{act}({','.join(w['ground'])})"
    out.append(f"definition {prefix}_w :: state where\n  \"{prefix}_w = {isa_state_literal(env, w['fnames'], w['valuation'])}\"\n")
    out.append(f"definition {prefix}_set :: \"(nat, state, action) normset\" where\n"
               f"  \"{prefix}_set = \\<lparr> norms = [(1, {terms[0]}), (2, {terms[1]})], priority = [] \\<rparr>\"\n")
    claim = (f"conflicting {prefix}_set {prefix}_w ({isa_action_term(env, ground)})" if kind == "conflict" else
             f"permitted {prefix}_set {prefix}_w ({isa_action_term(env, ground)}) \\<and> "
             f"forbidden {prefix}_set {prefix}_w ({isa_action_term(env, ground)})")
    simps = " ".join(["coherent_def", "conflicting_def", "obligatory_def", "forbidden_def", "permitted_def",
                      "deontic_def", "live_def", "fires_def", f"{prefix}_set_def", f"{prefix}_w_def",
                      *[f"{n}_def" for n in names], *defs])
    inv = "".join(f" \\<and> (\\<lambda>s. {isa_formula(env, f)}) {prefix}_w" for f in w["invariants"])
    out.append(f"theorem {prefix}_contradiction: \"coherent {prefix}_w{inv} \\<and> {claim}\"\n  by (auto simp add: {simps})\n")
    out.append("end")
    return "\n".join(out) + "\n"


def encoding_flags(n, log_entry):
    """Reasons to suspect that a norm's encoding, not the document, causes a conflict."""
    e = log_entry or {}
    flags = []
    if not n["guard"]["must_hold"] and not n["guard"]["must_not_hold"]:
        flags.append("unconditional")       # applies in every state
    if e.get("unmapped"):
        flags.append("conditions_dropped")  # conditions in the text with no symbol in the vocabulary
    if e.get("mapping_note"):
        flags.append("proxy_mapping")       # the action or a condition was mapped to a nearby or opposite symbol
    if e.get("modal_check") == "disagree":
        flags.append("force_disagrees")     # the encoded force disagrees with the modal words in the text
    return flags


def find_conflicts(run, t):
    from rtform import check
    env = json.loads((run.ws(t) / "vocab.json").read_text())
    data = json.loads(dataset_path(run, t).read_text())
    reg = [n for n in data["norms"] if n["type"] in REGULATIVE and "action" in n]
    log = {e["id"]: e for e in read_jsonl(run.ws(t) / "dataset" / "out" / "extraction_log.jsonl")
           if e.get("kind") == "norm" and e.get("id")}
    rows, theories = [], {}
    for a, b in itertools.combinations(reg, 2):
        if name_of(a["action"]) != name_of(b["action"]):
            continue
        kinds = {a["type"], b["type"]}
        kind = "conflict" if kinds == {"obligation", "prohibition"} else \
               "tension" if kinds == {"permission", "prohibition"} else None
        if kind is None:
            continue
        if a["type"] == "prohibition":  # the obligation or permission first
            a, b = b, a
        flags = {r["id"]: encoding_flags(r, log.get(r["id"])) for r in (a, b)}
        row = {"id": f"{t}_{a['id']}_{b['id']}", "kind": kind, "action": name_of(a["action"]),
               "norms": [a["id"], b["id"]], "flags": flags, "suspect": any(flags.values())}
        over = {o["norm"] for o in a.get("overrides", [])} | {o["norm"] for o in b.get("overrides", [])}
        try:
            w = joint_witness(env, a, b)
        except Exception as e:  # e.g. a symbol the vocabulary lacks
            row.update(status="error", error=str(e)[:200])
            rows.append(row)
            continue
        if w is None:
            row["status"] = "consistent"   # Z3: no coherent state where both guards hold
        elif {a["id"], b["id"]} & over:
            row["status"] = "resolved"     # both can apply, but an override settles it
        else:
            row["status"] = "contradiction"
        if w is not None:
            row["witness"] = {"ground_action": w["ground"], "true_facts": sorted(k for k, v in w["valuation"].items() if v)}
            theories[row["id"]] = isa_certificate(env, a, b, kind, w, f"p{len(theories)}")
        rows.append(row)
    if theories:
        res = check.check_isabelle_batch([(f"Pair_{i}", th) for i, th in enumerate(theories.values())])
        status = dict(zip(theories, (res.get(f"Pair_{i}", {}) for i in range(len(theories)))))
        for r in rows:
            if r["id"] in status:
                r["certified"] = status[r["id"]].get("status") == "ok"
                if not r["certified"]:
                    r["certificate_error"] = str(status[r["id"]].get("errors") or "")[:300]
    cdir = run.ws(t) / "conflicts"
    cdir.mkdir(exist_ok=True)
    for rid, th in theories.items():
        (cdir / f"{rid}.thy").write_text(th)
    (run.ws(t) / "conflicts.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    data["conflicts"] = rows
    (run.ws(t) / "dataset_with_conflicts.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
    c = collections.Counter((r["kind"], r["status"]) for r in rows)
    print(f"  {t}: {len(reg)} regulative norms, {len(rows)} same-action pairs with opposite force: {dict(c)}; "
          f"certified in Isabelle: {sum(1 for r in rows if r.get('certified'))} of {len(theories)}")


# ---------------------------------------------------------------- step 6: items

def choose_items(run, t, n_items, targets):
    from rtform.items import load_items
    env = json.loads((run.ws(t) / "vocab.json").read_text())
    items = load_items(dataset_path(run, t))
    res = oracle_check(items, env, targets)
    ok = [it for it in items if all(res[it["item_id"]].get(x) == "ok" for x in targets)]
    in_conflict = {i for r in json.loads((run.ws(t) / "conflicts.json").read_text())
                   if r["status"] in ("contradiction", "resolved") for i in r["norms"]}
    first = [it for it in ok if it["record"].get("id") in in_conflict]
    rest = spread([it for it in ok if it not in first], max(0, n_items - len(first)))
    write_jsonl(run.ws(t) / "items.jsonl", [dict(it, split="dataset") for it in first + rest])
    (run.ws(t) / "oracle.json").write_text(json.dumps(res, indent=1))
    print(f"  {t}: {len(items)} rules and definitions; oracle passes: {len(ok)}; chosen: {len(first)} from "
          f"conflicts + {len(rest)} others")


# ---------------------------------------------------------------- step 8: collect

def collect(run, tags):
    out = {"run": run.a.run, "date": time.strftime("%Y-%m-%d %H:%M"), "docs": {}}
    for t in tags:
        ws = run.ws(t)
        data = json.loads(dataset_path(run, t).read_text())
        tri = collections.Counter(x["label"] for x in read_jsonl(ws / "dataset" / "out" / "triage.jsonl"))
        sents = {s["sid"]: s for s in read_jsonl(ws / "dataset" / "sentences.jsonl")}
        by_id = {n["id"]: n for n in data["norms"]}
        vname = {v["id"]: v["name"] for v in data["values"]}
        rows = json.loads((ws / "conflicts.json").read_text()) if (ws / "conflicts.json").exists() else []
        for r in rows:
            r["detail"] = [{"id": i, "type": by_id[i]["type"], "action": by_id[i]["action"],
                            "standalone": by_id[i]["standalone"], "source": by_id[i]["source_span"]["verbatim_text"],
                            "values": [f"{x['relation']} {vname.get(x['value'], x['value'])}" for x in by_id[i]["values"]]}
                           for i in r["norms"]]
        rt = []
        csv_path = ws / "runs" / "pilot" / "results.csv"
        if csv_path.exists():
            groups = collections.defaultdict(list)
            for row in csv.DictReader(csv_path.open()):
                groups[(row["cond"], row["target"])].append(row)
            for (cond, target), g in sorted(groups.items()):
                num = lambda k: [float(x[k]) for x in g if x[k] not in ("", "None")]
                ok = [x for x in g if x["status"] == "ok" and x["has_witness"].lower() == "true"]
                rt.append({"cond": cond, "target": target, "n": len(g), "compiles": len(ok) / len(g),
                           "slot_match": sum(num("judge_slot_match")) / max(1, len(num("judge_slot_match"))),
                           "critical_error": sum(num("judge_critical_error")) / max(1, len(num("judge_critical_error"))),
                           "lexical_f1": sum(num("lexical_f1")) / max(1, len(num("lexical_f1")))})
        out["docs"][t] = {
            "doc": DOCS[t][0], "sentences": len(sents), "triage": dict(tri),
            "norms": dict(collections.Counter(n["type"] for n in data["norms"])),
            "counts_as": len(data["counts_as"]),
            "unsupported": dict(collections.Counter(u["reason"] for u in data["unsupported_clauses"])),
            "values": [{"id": v["id"], "name": v["name"], "description": v["description"],
                        "ranked_above": v.get("ranked_above", []),
                        "linked_norms": sum(1 for n in data["norms"] for x in n["values"] if x["value"] == v["id"])}
                       for v in data["values"]],
            "conflicts": rows, "round_trip": rt}
    (run.root / "results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(f"written to {run.root / 'results.json'}")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", default="exp2", help="workspace name under runs/ (default exp2)")
    ap.add_argument("--docs", default="cc,ms", help="cc, ms or both (default)")
    ap.add_argument("--pages", type=int, default=20, help="Constitution body pages (default 20)")
    ap.add_argument("--items", type=int, default=20, help="round-trip items per document (default 20)")
    ap.add_argument("--no-isabelle", action="store_true", help="Lean only in the round trip (conflicts still need Isabelle)")
    ap.add_argument("--from-step", type=int, default=1)
    ap.add_argument("--until-step", type=int, default=8)
    ap.add_argument("--fresh", action="store_true", help="delete this run's workspace first")
    a = ap.parse_args()
    tags = [t.strip() for t in a.docs.split(",") if t.strip()]
    targets = ["lean"] if a.no_isabelle else ["lean", "isabelle"]

    needs_key = any(a.from_step <= s <= a.until_step for s in (3, 4, 7))
    key = os.environ.get("OPENROUTER_API_KEY")
    if needs_key and not key:
        key = getpass.getpass("OpenRouter API key (input hidden): ").strip()
    if needs_key and not key:
        sys.exit("no key given")
    a.fewshot = 2
    run = Runner(a, key)

    def small(first, last):
        cmd = [PY, "small_experiment.py", "--run", a.run, "--docs", a.docs, "--pages", str(a.pages),
               "--items", str(a.items), "--from-step", str(first), "--until-step", str(last)]
        if a.fresh and first == 1:
            cmd.append("--fresh")
        if a.no_isabelle:
            cmd.append("--no-isabelle")
        env = dict(os.environ, **({"OPENROUTER_API_KEY": key} if key else {}))
        if subprocess.run(cmd, cwd=HARNESS, env=env).returncode:
            sys.exit(f"small_experiment.py steps {first}-{last} failed; fix the cause and re-run with --from-step {first}")

    if a.from_step <= 3 and a.until_step >= 1:
        small(max(1, a.from_step), min(3, a.until_step))
    if run.step(4, "values: from the value sentences, with links to rules"):
        import yaml
        cfg = yaml.safe_load((HARNESS / "configs" / "or_extract.yaml").read_text())
        if key:
            os.environ["OPENROUTER_API_KEY"] = key
        for t in tags:
            extract_values(run, t, cfg)
    if run.step(5, "conflicts: same action, opposite force; Z3 witness, Isabelle certificate"):
        for t in tags:
            find_conflicts(run, t)
    if run.step(6, f"items: oracle check; conflict rules first, up to {a.items}"):
        for t in tags:
            choose_items(run, t, a.items, targets)
    if a.from_step <= 7 <= a.until_step:
        small(5, 6)
    if run.step(8, "collect"):
        collect(run, tags)
    print(f"\nfinished in {(time.time() - run.t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
