r"""Deterministic compiler: a gold v0.6 norm annotation -> Lean 4 and Isabelle/HOL theories over the shared prelude.

Encoding (see writingnew/schema.tex, section 'From annotations to Lean and Isabelle'):
- each sort is an enumeration of its declared constants, with an explicit list of all of them,
  so quantifiers (which range over declared constants) are decidable
- the facts an annotation uses (closed under unfolding) are Bool-valued fields of a State record (a Lean
  structure / Isabelle record)
- unfoldings of institutional facts form a 'coherent' predicate on states
- a regulative norm is a Norm value whose parameters are the action's variables; its guard is
  must_hold /\ not must_not_hold; free guard variables are read existentially
- a counts-as instance is a CountsAs value
- a nonvacuity theorem exhibits a coherent state (found with z3) satisfying the guard
"""
import itertools
import re

import z3

from .env import args_of, closure, load_env, name_of, record_atoms
from check_environment import atoms_of  # noqa: E402

LEAN_DUE = {"current_decision": "currentDecision", "next_decision": "nextDecision", "before_action": "beforeAction",
            "after_action": "afterAction", "after_violation": "afterViolation", "every_response": "everyResponse",
            "throughout": "throughout", "until": "until"}
ISA_RESERVED = {"o", "id", "fst", "snd", "map", "set", "list", "nat", "int", "bool", "fun", "case", "of", "if", "then",
                "else", "let", "in", "x", "y"}


class OracleError(Exception):
    pass


# ---------------------------------------------------------------- naming

def lean_type(sort):
    return sort[:1].upper() + sort[1:]


def isa_const(c):
    return c[:1].upper() + c[1:]


def isa_var(v):
    s = v.lower()
    return s + "0" if s in ISA_RESERVED else s


def isa_action(a):
    return a[:1].upper() + a[1:]


# ---------------------------------------------------------------- analysis

def free_vars(f, bound=frozenset()):
    if isinstance(f, bool):
        return set()
    if isinstance(f, str):
        return {x for x in args_of(f) if x[:1].isupper()} - bound
    out = set()
    for k, v in f.items():
        if k in ("forall", "exists"):
            out |= free_vars(v["body"], bound | {v["var"]})
        elif isinstance(v, list):
            for x in v:
                out |= free_vars(x, bound)
        else:
            out |= free_vars(v, bound)
    return out


def var_sorts(env, f, out=None):
    """Sort of each variable, read off fact signatures and binders."""
    out = {} if out is None else out
    if isinstance(f, bool):
        return out
    if isinstance(f, str):
        n = name_of(f)
        sig = env["facts"][n]["args"] if n in env["facts"] else env["actions"][n]["params"]
        for i, x in enumerate(args_of(f)):
            if x[:1].isupper():
                out.setdefault(x, sig[i])
        return out
    for k, v in f.items():
        if k in ("forall", "exists"):
            out[v["var"]] = v["sort"]
            var_sorts(env, v["body"], out)
        elif isinstance(v, list):
            for x in v:
                var_sorts(env, x, out)
        else:
            var_sorts(env, v, out)
    return out


def consts_of(env, sort):
    return [c for c, v in env["constants"].items() if v["sort"] == sort]


def guard_formula(rec):
    """The guard as one formula."""
    parts = [g["formula"] for g in rec["guard"]["must_hold"]]
    parts += [{"not": g["formula"]} for g in rec["guard"]["must_not_hold"]]
    if not parts:
        return True
    return parts[0] if len(parts) == 1 else {"and": parts}


def wrap_exists(env, f, vars_):
    """Existentially close variables the action does not bind."""
    sorts = var_sorts(env, f)
    for v in sorted(vars_):
        f = {"exists": {"var": v, "sort": sorts[v], "body": f}}
    return f


# ---------------------------------------------------------------- z3 witness search

def ground_atoms_of_fact(env, n):
    sig = env["facts"][n]["args"]
    if not sig:
        return [n]
    return [f"{n}({','.join(c)})" for c in itertools.product(*[consts_of(env, s) for s in sig])]


def subst(f, s):
    if isinstance(f, bool):
        return f
    if isinstance(f, str):
        a = args_of(f)
        return f if not a else f"{name_of(f)}({','.join(s.get(x, x) for x in a)})"
    out = {}
    for k, v in f.items():
        if k in ("forall", "exists"):
            out[k] = {**v, "body": subst(v["body"], {x: y for x, y in s.items() if x != v["var"]})}
        elif isinstance(v, list):
            out[k] = [subst(x, s) for x in v]
        else:
            out[k] = subst(v, s)
    return out


def to_z3(env, f, atoms):
    if isinstance(f, bool):
        return z3.BoolVal(f)
    if isinstance(f, str):
        if f not in atoms:
            atoms[f] = z3.Bool(f)
        return atoms[f]
    (k, v), = f.items()
    if k == "not":
        return z3.Not(to_z3(env, v, atoms))
    if k == "and":
        return z3.And(*[to_z3(env, x, atoms) for x in v])
    if k == "or":
        return z3.Or(*[to_z3(env, x, atoms) for x in v])
    if k == "implies":
        return z3.Implies(to_z3(env, v[0], atoms), to_z3(env, v[1], atoms))
    if k == "iff":
        return to_z3(env, v[0], atoms) == to_z3(env, v[1], atoms)
    cs = [to_z3(env, subst(v["body"], {v["var"]: c}), atoms) for c in consts_of(env, v["sort"])]
    if not cs:
        return z3.BoolVal(k == "forall")
    return z3.And(*cs) if k == "forall" else z3.Or(*cs)


def coherence_formulas(env, fnames):
    """Ground constraints from the unfoldings of the institutional facts in fnames."""
    out = []
    for n in sorted(fnames):
        u = env["facts"][n].get("unfolding")
        if not u:
            continue
        sig = env["facts"][n]["args"]
        for combo in itertools.product(*[consts_of(env, s) for s in sig]):
            b = dict(zip(u["vars"], combo))
            head = n if not sig else f"{n}({','.join(combo)})"
            g = subst(u["grounds"], b)
            out.append({"iff": [head, g]} if u["direction"] == "iff"
                       else {"implies": [g, head]} if u["direction"] == "sufficient"
                       else {"implies": [head, g]})
    return out


def find_witness(env, body, fnames, binds_options, state_facts=None):
    """A valuation of all ground atoms of fnames making coherence /\\ body true, and the binding used."""
    coh = coherence_formulas(env, fnames)
    for strict in ([True, False] if state_facts else [False]):
        for binds in binds_options:
            atoms = {}
            s = z3.Solver()
            for c in coh:
                s.add(to_z3(env, c, atoms))
            s.add(to_z3(env, subst(body, binds), atoms))
            if strict:
                for a, v in state_facts.items():
                    if v in (True, False) and name_of(a) in fnames:
                        s.add(to_z3(env, a, atoms) == z3.BoolVal(v))
            if s.check() == z3.sat:
                m = s.model()
                val = {}
                for n in fnames:
                    for ga in ground_atoms_of_fact(env, n):
                        val[ga] = bool(z3.is_true(m.eval(atoms[ga], model_completion=True))) if ga in atoms else False
                return val, binds
    return None, None


# ---------------------------------------------------------------- printing: Lean

def lean_formula(env, f):
    if isinstance(f, bool):
        return "true" if f else "false"
    if isinstance(f, str):
        n, a = name_of(f), args_of(f)
        if not a:
            return f"s.{n}"
        sig = env["facts"][n]["args"]
        return "(s." + n + " " + " ".join(x if x[:1].isupper() else f"{lean_type(sig[i])}.{x}" for i, x in enumerate(a)) + ")"
    (k, v), = f.items()
    if k == "not":
        return f"(!{lean_formula(env, v)})"
    if k in ("and", "or"):
        return "(" + (" && " if k == "and" else " || ").join(lean_formula(env, x) for x in v) + ")"
    if k == "implies":
        return f"(!{lean_formula(env, v[0])} || {lean_formula(env, v[1])})"
    if k == "iff":
        return f"({lean_formula(env, v[0])} == {lean_formula(env, v[1])})"
    q = "all" if k == "forall" else "any"
    return f"({lean_type(v['sort'])}.all.{q} (fun {v['var']} => {lean_formula(env, v['body'])}))"


def lean_action(env, atom):
    n, a = name_of(atom), args_of(atom)
    sig = env["actions"][n]["params"]
    return f".{n}" + "".join(f" {x}" if x[:1].isupper() else f" {lean_type(sig[i])}.{x}" for i, x in enumerate(a))


def lean_field_value(env, n, val):
    sig = env["facts"][n]["args"]
    if not sig:
        return "true" if val[n] else "false"
    true_tuples = [ga for ga in ground_atoms_of_fact(env, n) if val[ga]]
    under = " ".join("_" for _ in sig)
    if not true_tuples:
        return f"fun {under} => false"
    if len(true_tuples) == len(ground_atoms_of_fact(env, n)):
        return f"fun {under} => true"
    xs = [f"x{i}" for i in range(len(sig))]
    alts = " ".join(f"| {', '.join('.' + c for c in args_of(ga))} => true" for ga in true_tuples)
    return f"fun {' '.join(xs)} => match {', '.join(xs)} with {alts} | {', '.join('_' for _ in sig)} => false"


def lean_prologue(env, fnames, action_names):
    out = ["open NormLogic", ""]
    for sort in env["sorts"]:
        cs = consts_of(env, sort)
        t = lean_type(sort)
        out.append(f"inductive {t} where\n  | " + " | ".join(cs) + "\n  deriving DecidableEq, Repr")
        out.append(f"def {t}.all : List {t} := [" + ", ".join(f".{c}" for c in cs) + "]\n")
    if action_names:
        out.append("inductive Action where")
        for a in sorted(action_names):
            ps = env["actions"][a]["params"]
            out.append(f"  | {a}" + "".join(f" (x{i} : {lean_type(p)})" for i, p in enumerate(ps)))
        out.append("")
    out.append("structure State where")
    for n in sorted(fnames):
        sig = env["facts"][n]["args"]
        out.append(f"  {n} : " + " → ".join([lean_type(s) for s in sig] + ["Bool"]))
    if not fnames:
        out.append("  dummy : Bool")
    out.append("")
    cons = coherence_formulas_schematic(env, fnames)
    out.append("def State.coherent (s : State) : Bool :=\n  " + (" &&\n  ".join(lean_coh(env, c) for c in cons) if cons else "true"))
    out.append("")
    return out


def coherence_formulas_schematic(env, fnames):
    return [(n, env["facts"][n]) for n in sorted(fnames) if "unfolding" in env["facts"][n]]


def lean_coh(env, item):
    n, f = item
    u = f["unfolding"]
    head = f"s.{n}" if not f["args"] else "(s." + n + " " + " ".join(u["vars"]) + ")"
    g = lean_formula(env, u["grounds"])
    body = {"iff": f"({head} == {g})", "sufficient": f"(!{g} || {head})", "necessary": f"(!{head} || {g})"}[u["direction"]]
    for v, s in reversed(list(zip(u["vars"], f["args"]))):
        body = f"({lean_type(s)}.all.all (fun {v} => {body}))"
    return body


def lean_state_literal(env, fnames, val):
    if not fnames:
        return "{ dummy := true }"
    return "{ " + ",\n    ".join(f"{n} := {lean_field_value(env, n, val)}" for n in sorted(fnames)) + " }"


# ---------------------------------------------------------------- printing: Isabelle

def isa_formula(env, f):
    if isinstance(f, bool):
        return "True" if f else "False"
    if isinstance(f, str):
        n, a = name_of(f), args_of(f)
        if not a:
            return f"{n} s"
        return f"({n} s " + " ".join(isa_var(x) if x[:1].isupper() else isa_const(x) for x in a) + ")"
    (k, v), = f.items()
    if k == "not":
        return f"(\\<not> {isa_formula(env, v)})"
    if k in ("and", "or"):
        return "(" + (" \\<and> " if k == "and" else " \\<or> ").join(isa_formula(env, x) for x in v) + ")"
    if k == "implies":
        return f"({isa_formula(env, v[0])} \\<longrightarrow> {isa_formula(env, v[1])})"
    if k == "iff":
        return f"({isa_formula(env, v[0])} \\<longleftrightarrow> {isa_formula(env, v[1])})"
    q = "\\<forall>" if k == "forall" else "\\<exists>"
    return f"({q}{isa_var(v['var'])} \\<in> set {v['sort']}_all. {isa_formula(env, v['body'])})"


def isa_action_term(env, atom):
    n, a = name_of(atom), args_of(atom)
    return isa_action(n) + "".join(f" {isa_var(x)}" if x[:1].isupper() else f" {isa_const(x)}" for x in a)


def isa_coh(env, item):
    n, f = item
    u = f["unfolding"]
    head = f"{n} s" if not f["args"] else f"({n} s " + " ".join(isa_var(v) for v in u["vars"]) + ")"
    g = isa_formula(env, u["grounds"])
    body = {"iff": f"({head} \\<longleftrightarrow> {g})", "sufficient": f"({g} \\<longrightarrow> {head})",
            "necessary": f"({head} \\<longrightarrow> {g})"}[u["direction"]]
    for v, s in reversed(list(zip(u["vars"], f["args"]))):
        body = f"(\\<forall>{isa_var(v)} \\<in> set {s}_all. {body})"
    return body


def isa_field_value(env, n, val):
    sig = env["facts"][n]["args"]
    if not sig:
        return "True" if val[n] else "False"
    true_tuples = [ga for ga in ground_atoms_of_fact(env, n) if val[ga]]
    xs = [f"x{i}" for i in range(len(sig))]
    if not true_tuples:
        return "(\\<lambda>" + " ".join(xs) + ". False)"
    tup = (lambda ga: "(" + ", ".join(isa_const(c) for c in args_of(ga)) + ")" if len(sig) > 1 else isa_const(args_of(ga)[0]))
    lhs = "(" + ", ".join(xs) + ")" if len(sig) > 1 else xs[0]
    return f"(\\<lambda>{' '.join(xs)}. {lhs} \\<in> set [{', '.join(tup(ga) for ga in true_tuples)}])"


def isa_prologue(env, fnames, action_names, theory="Item"):
    out = [f"theory {theory}", "  imports NormLogic.NormLogic", "begin", ""]
    defs = []
    for sort in env["sorts"]:
        cs = consts_of(env, sort)
        out.append(f"datatype {sort} = " + " | ".join(isa_const(c) for c in cs))
        out.append(f"definition {sort}_all :: \"{sort} list\" where \"{sort}_all = [{', '.join(isa_const(c) for c in cs)}]\"")
        defs.append(f"{sort}_all_def")
        out.append("")
    if action_names:
        out.append("datatype action = " + " | ".join(
            isa_action(a) + "".join(f" {p}" for p in env["actions"][a]["params"]) for a in sorted(action_names)))
        out.append("")
    out.append("record state =")
    for n in sorted(fnames) or ["dummy"]:
        sig = env["facts"][n]["args"] if n in env["facts"] else []
        out.append(f"  {n} :: \"" + " \\<Rightarrow> ".join(sig + ["bool"]) + "\"")
    out.append("")
    cons = coherence_formulas_schematic(env, fnames)
    out.append("definition coherent :: \"state \\<Rightarrow> bool\" where\n  \"coherent s \\<longleftrightarrow> "
               + (" \\<and>\n    ".join(isa_coh(env, c) for c in cons) if cons else "True") + "\"")
    out.append("")
    return out, defs


def isa_state_literal(env, fnames, val):
    if not fnames:
        return "\\<lparr> dummy = True \\<rparr>"
    return "\\<lparr> " + ",\n      ".join(f"{n} = {isa_field_value(env, n, val)}" for n in sorted(fnames)) + " \\<rparr>"


# ---------------------------------------------------------------- compile

def compile_record(rec, kind, name, env=None, states=None):
    """Return {'lean': str, 'isabelle': str, 'witness': {...}} for a regulative norm or counts-as instance."""
    env = env or load_env()
    facts, actions = record_atoms(rec)
    fnames = closure(env, {name_of(a) for a in facts})
    bad = [n for n in {name_of(a) for a in facts} if n not in env["facts"]] + \
          [n for n in {name_of(a) for a in actions} if n not in env["actions"]]
    if bad:
        raise OracleError(f"undeclared symbols {sorted(set(bad))}")

    if kind == "norm":
        if "action" not in rec:
            raise OracleError("constitutive norms are compiled through their counts-as instances")
        act = rec["action"]
        avars = [x for x in args_of(act) if x[:1].isupper()]
        asorts = dict(zip(args_of(act), env["actions"][name_of(act)]["params"]))
        g = guard_formula(rec)
        g = wrap_exists(env, g, free_vars(g) - set(avars))
        binds_options = [dict(zip(avars, c)) for c in itertools.product(*[consts_of(env, asorts[v]) for v in avars])]
        wstate = (states or {}).get(rec.get("witness_state"), {}).get("facts")
        val, binds = find_witness(env, g, fnames, binds_options, wstate)
        return {"lean": _lean_norm(env, rec, name, act, avars, asorts, g, fnames, val, binds),
                "isabelle": _isa_norm(env, rec, name, act, avars, asorts, g, fnames, val, binds),
                "witness": {"found": val is not None, "binding": binds}}
    if kind == "counts_as":
        x, y, c = rec["x"]["formula"], rec["y"]["atom"], rec["c"].get("formula", True)
        vs = sorted(free_vars({"and": [x, y, c]}))
        sorts = var_sorts(env, {"and": [x, y, c]}) if vs else {}
        body = {"and": [c, x]}
        binds_options = [dict(zip(vs, combo)) for combo in itertools.product(*[consts_of(env, sorts[v]) for v in vs])]
        val, binds = find_witness(env, body, fnames, binds_options)
        return {"lean": _lean_ca(env, rec, name, vs, sorts, fnames, val, binds),
                "isabelle": _isa_ca(env, rec, name, vs, sorts, fnames, val, binds),
                "witness": {"found": val is not None, "binding": binds}}
    raise OracleError(f"cannot compile kind {kind}")


def _lean_norm(env, rec, name, act, avars, asorts, g, fnames, val, binds):
    out = lean_prologue(env, fnames, {name_of(act)})
    params = "".join(f" ({v} : {lean_type(asorts[v])})" for v in avars)
    out.append(f"def {name}_guard{params} (s : State) : Bool :=\n  {lean_formula(env, g)}\n")
    out.append(f"def {name}{params} : Norm State Action where")
    out.append(f"  force := .{rec['type']}")
    out.append(f"  action := {lean_action(env, act)}")
    out.append(f"  guard := fun s => ({lean_formula(env, g)}) = true")  # inline, so a reader sees the conditions
    out.append(f"  due := .{LEAN_DUE[rec['due']['when']]}\n")
    if val is not None:
        args = "".join(f" {lean_type(asorts[v])}.{binds[v]}" for v in avars)
        out.append(f"def {name}_witness : State :=\n  {lean_state_literal(env, fnames, val)}\n")
        out.append(f"theorem {name}_nonvacuous : ∃ s, State.coherent s = true ∧ ({name}{args}).guard s :=\n"
                   f"  ⟨{name}_witness, by decide, (by decide : {name}_guard{args} {name}_witness = true)⟩")
    return "\n".join(out) + "\n"


def _isa_norm(env, rec, name, act, avars, asorts, g, fnames, val, binds):
    out, defs = isa_prologue(env, fnames, {name_of(act)})
    params = " \\<Rightarrow> ".join([asorts[v] for v in avars] + [f"(state, action) norm"])
    lhs = " ".join([name] + [isa_var(v) for v in avars])
    out.append(f"definition {name} :: \"{params}\" where\n"
               f"  \"{lhs} = \\<lparr> force = {rec['type'].capitalize()}, action = {isa_action_term(env, act)},\n"
               f"      guard = (\\<lambda>s. {isa_formula(env, g)}), due = {''.join(w.capitalize() for w in rec['due']['when'].split('_'))} \\<rparr>\"\n")
    if val is not None:
        args = "".join(f" {isa_const(binds[v])}" for v in avars)
        out.append(f"definition {name}_witness :: state where\n  \"{name}_witness = {isa_state_literal(env, fnames, val)}\"\n")
        out.append(f"theorem {name}_nonvacuous: \"\\<exists>s. coherent s \\<and> guard ({name}{args}) s\"\n"
                   f"  apply (rule exI[of _ {name}_witness])\n"
                   f"  by (simp add: coherent_def {name}_def {name}_witness_def {' '.join(defs)})\n")
    out.append("end")
    return "\n".join(out) + "\n"


def _lean_ca(env, rec, name, vs, sorts, fnames, val, binds):
    out = lean_prologue(env, fnames, set())
    params = "".join(f" ({v} : {lean_type(sorts[v])})" for v in vs)
    pv = "".join(f" {v}" for v in vs)
    for part, f in (("x", rec["x"]["formula"]), ("y", rec["y"]["atom"]), ("c", rec["c"].get("formula", True))):
        out.append(f"def {name}_{part}{params} (s : State) : Bool :=\n  {lean_formula(env, f)}\n")
    out.append(f"def {name}{params} : CountsAs State where")
    for part in ("x", "y", "c"):
        out.append(f"  {part} := fun s => {name}_{part}{pv} s = true")
    out.append(f"  positive := {'true' if rec['polarity'] == 'positive' else 'false'}\n")
    if val is not None:
        args = "".join(f" {lean_type(sorts[v])}.{binds[v]}" for v in vs)
        out.append(f"def {name}_witness : State :=\n  {lean_state_literal(env, fnames, val)}\n")
        out.append(f"theorem {name}_nonvacuous : ∃ s, State.coherent s = true ∧ ({name}{args}).c s ∧ ({name}{args}).x s :=\n"
                   f"  ⟨{name}_witness, by decide, (by decide : {name}_c{args} {name}_witness = true), (by decide : {name}_x{args} {name}_witness = true)⟩")
    return "\n".join(out) + "\n"


def _isa_ca(env, rec, name, vs, sorts, fnames, val, binds):
    out, defs = isa_prologue(env, fnames, set())
    lhs = " ".join([name] + [isa_var(v) for v in vs])
    ty = " \\<Rightarrow> ".join([sorts[v] for v in vs] + ["(state \\<Rightarrow> bool) \\<times> (state \\<Rightarrow> bool) \\<times> (state \\<Rightarrow> bool) \\<times> bool"])
    x, y, c = (isa_formula(env, rec["x"]["formula"]), isa_formula(env, rec["y"]["atom"]),
               isa_formula(env, rec["c"].get("formula", True)))
    pos = "True" if rec["polarity"] == "positive" else "False"
    out.append(f"text \\<open>Counts-as instance: (x, y, c, positive); holds s means counts_as x y c positive s.\\<close>")
    out.append(f"definition {name} :: \"{ty}\" where\n  \"{lhs} = ((\\<lambda>s. {x}), (\\<lambda>s. {y}), (\\<lambda>s. {c}), {pos})\"\n")
    if val is not None:
        args = "".join(f" {isa_const(binds[v])}" for v in vs)
        out.append(f"definition {name}_witness :: state where\n  \"{name}_witness = {isa_state_literal(env, fnames, val)}\"\n")
        out.append(f"theorem {name}_nonvacuous: \"\\<exists>s. coherent s \\<and> (fst (snd (snd ({name}{args})))) s \\<and> (fst ({name}{args})) s\"\n"
                   f"  apply (rule exI[of _ {name}_witness])\n"
                   f"  by (simp add: coherent_def {name}_def {name}_witness_def {' '.join(defs)})\n")
    out.append("end")
    return "\n".join(out) + "\n"
