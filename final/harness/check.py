"""Prover checks for Lean 4 and Isabelle/HOL, made lossless.

Changes from an earlier version:
  * no truncation of prover output (errors were previously capped at 6000 chars); full stdout/stderr, exit code, the exact
    command and the full per-session Isabelle `build_log -U` are returned;
  * candidate Lean files are written to dec2/.tmp (the environment is used read-only via `lake env lean`);
  * `import ShallowDeontic` is resolved by inlining harness/provers/lean_shallow/ShallowDeontic.lean after the
    import block; the line offset is recorded so error lines can be mapped back to the candidate;
  * normalisation steps are recorded (original code, normalised code, list of steps applied).

Result keys: target, status ('ok'|'error'|'timeout'|'banned'|'bad_import'|'not_run'), banned [{pattern,line,text}],
imports, bad_imports, stats, code_original, code_checked, normalisation [steps], inlined {name: line_offset},
cmd, returncode, stdout, stderr, build_log, seconds.
"""
import os
import re
import threading
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

from . import isakeywords
from .paths import ENVS, ISA_HOME, LEAN_DIR, LOGIKEY, SHALLOW_LEAN, TMP

LEAN_BANNED = [r"\bsorry\b", r"\badmit\b", r"\bnative_decide\b", r"@\[implemented_by", r"\bunsafe\b"]
ISA_BANNED = [r"\bsorry\b", r"\boops\b", r"\bquick_and_dirty\b"]
LEAN_ALLOWED = ("Init", "Std", "Lean", "Mathlib", "Cslib", "ShallowDeontic", "NormBench")
LOCAL_LIBS = {"ShallowDeontic": SHALLOW_LEAN, "NormBench": SHALLOW_LEAN.parent / "NormBench.lean"}  # inlined
LEAN_STATS = {"definitions": r"^\s*(?:@\[[^\]]*\]\s*)?(?:noncomputable\s+|private\s+|protected\s+)*(?:def|abbrev)\b",
              "theorems": r"^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+)*(?:theorem|lemma|example)\b",
              "axioms": r"^\s*(?:private\s+)?axiom\b",
              "types": r"^\s*(?:structure|inductive|class|opaque)\b",
              "constants": r"^\s*(?:variable|constant|opaque)\b"}
ISA_STATS = {"definitions": r"^\s*(?:definition|abbreviation|fun|primrec|function)\b",
             "theorems": r"^\s*(?:lemma|theorem|corollary|proposition)\b",
             "axioms": r"^\s*axiomatization\b",
             "types": r"^\s*(?:datatype|typedecl|record|type_synonym|codatatype)\b",
             "constants": r"^\s*consts\b"}


def tool_env():
    env = dict(os.environ)
    env.pop("OPENROUTER_API_KEY", None)  # provers never need the key
    env["ELAN_HOME"] = str(ENVS / ".elan")
    env["XDG_CACHE_HOME"] = str(ENVS / ".cache")
    env["MATHLIB_CACHE_DIR"] = str(ENVS / ".cache" / "mathlib")
    env["PATH"] = f"{ENVS / '.elan' / 'bin'}:{env.get('PATH', '')}"
    return env


def isabelle_bin():
    cands = [os.environ.get("ISABELLE_BIN"), shutil.which("isabelle"),
             *sorted(str(p) for p in Path("/Applications").glob("Isabelle*.app/bin/isabelle"))]
    return next((c for c in cands if c and Path(c).exists()), None)


def extract_code(raw):
    """(code, info): the longest fenced block, or the text after an unclosed fence (a cut-off answer)."""
    # a language tag glued to the code ("```leandef candidate ...") is read as tag + newline + code
    raw = re.sub(r"```(lean4|lean(?!4)|isabelle|isar)(?=[^\s`])", r"```\1\n", raw)
    blocks = re.findall(r"```[a-zA-Z0-9_-]*\n(.*?)```", raw, flags=re.S)
    opened = re.search(r"```[a-zA-Z0-9_-]*\n", raw)
    n = raw.count("```")
    if blocks:
        tail = raw[raw.rfind("```") + 3:] if n % 2 else ""
        code = max([*blocks, tail], key=len)
        return code.strip() + "\n", {"fenced_blocks": len(blocks), "unclosed_fence": n % 2 == 1, "no_fence": False}
    if opened:
        return raw[opened.end():].strip() + "\n", {"fenced_blocks": 0, "unclosed_fence": True, "no_fence": False}
    return raw.strip() + "\n", {"fenced_blocks": 0, "unclosed_fence": False, "no_fence": True}


def stats(code, target):
    pats = LEAN_STATS if target == "lean" else ISA_STATS
    s = {k: len(re.findall(p, code, flags=re.M)) for k, p in pats.items()}
    s["lines"] = code.count("\n")
    return s


def _blank_comments(code, target):
    r"""Replace comments and string literals by spaces (same length, newlines kept) so banned-token search
    only sees code. Lean: -- line, /- block -/ (nested), "strings"; Isabelle: (* *), \<open>..\<close>, "inner"."""
    keep = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    if target == "lean":
        out, depth, i, buf = [], 0, 0, list(code)
        while i < len(code):
            if code.startswith("/-", i):
                depth += 1
            if depth:
                if code.startswith("-/", i):
                    depth -= 1
                    buf[i] = buf[i + 1] = " "
                    i += 2
                    continue
                if buf[i] != "\n":
                    buf[i] = " "
            i += 1
        code = "".join(buf)
        code = re.sub(r"--[^\n]*", keep, code)
        return re.sub(r'"(?:[^"\\\n]|\\.)*"', keep, code)
    code = re.sub(r"\(\*.*?\*\)", keep, code, flags=re.S)
    return re.sub(r"\\<open>.*?\\<close>|‹.*?›", keep, code, flags=re.S)


def banned(code, target):
    out = []
    scan = _blank_comments(code, target)
    for p in (LEAN_BANNED if target == "lean" else ISA_BANNED):
        for m in re.finditer(p, scan, flags=re.M):
            line = code.count("\n", 0, m.start()) + 1
            out.append({"pattern": p, "line": line, "text": code.splitlines()[line - 1] if code.splitlines() else ""})
    return out


# ---------------------------------------------------------------- Lean

def lean_imports(code):
    return re.findall(r"^\s*import\s+([\w.]+)", code, flags=re.M)


_IMPORT_LINE = re.compile(r"^\s*import\s+[\w.]+[^\n]*\n?", re.M)


def normalise_lean(code):
    steps, imps = [], lean_imports(code)
    body = _IMPORT_LINE.sub("", code)
    if imps and code.lstrip().split("\n", 1)[0].strip() != f"import {imps[0]}":
        steps.append("moved import lines to the top")
    # a local library may itself import modules (ShallowDeontic imports CSLib); those imports are hoisted to the
    # top of the file together with the candidate's own, and the library body is inlined after them.
    libs = [(n, p) for n, p in LOCAL_LIBS.items() if n in imps]
    lib_texts = {n: p.read_text() for n, p in libs}
    all_imps = [i for i in imps if i not in LOCAL_LIBS] + [i for n in lib_texts for i in lean_imports(lib_texts[n])]
    head = "".join(f"import {i}\n" for i in dict.fromkeys(all_imps))
    inlined = {}
    for libname, libpath in libs:
        lib = _IMPORT_LINE.sub("", lib_texts[libname])
        inlined[libname] = {"after_line": head.count("\n"), "lines": lib.count("\n") + 1}
        head += lib + "\n"
        steps.append(f"inlined {libpath.name} in place of `import {libname}`")
    return head + body, steps, inlined


def check_lean(name, code, timeout=900):
    t0 = time.time()
    original = code
    code, steps, inlined = normalise_lean(code)
    imps = lean_imports(original)
    bad_imp = [i for i in imps if i.split(".")[0] not in LEAN_ALLOWED]
    res = {"target": "lean", "imports": imps, "bad_imports": bad_imp, "banned": banned(original, "lean"),
           "stats": stats(original, "lean"), "code_original": original, "code_checked": code,
           "normalisation": steps, "inlined": inlined, "cmd": None, "returncode": None, "stdout": "", "stderr": "",
           "build_log": None}
    if bad_imp:
        return {**res, "status": "bad_import", "seconds": 0.0}
    d = TMP / "lean"
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{name}_{uuid.uuid4().hex[:8]}.lean"
    f.write_text(code)
    lake = ENVS / ".elan" / "bin" / "lake"
    cmd = [str(lake), "env", "lean", str(f)]
    res["cmd"] = " ".join(cmd)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=LEAN_DIR, env=tool_env())
    except subprocess.TimeoutExpired as e:
        return {**res, "status": "timeout", "stdout": _s(e.stdout), "stderr": _s(e.stderr) + f"\n[harness] lean timed out after {timeout}s",
                "seconds": time.time() - t0}
    except FileNotFoundError:
        return {**res, "status": "not_run", "stderr": f"lake not found at {lake}", "seconds": 0.0}
    finally:
        f.unlink(missing_ok=True)
    out = p.stdout.replace(str(f), f"{name}.lean")
    err = p.stderr.replace(str(f), f"{name}.lean")
    ok = p.returncode == 0 and not re.search(r":\d+:\d+: error", out + err)
    status = "banned" if res["banned"] else ("ok" if ok else "error")
    return {**res, "status": status, "compiled": ok, "returncode": p.returncode, "stdout": out, "stderr": err,
            "seconds": time.time() - t0}


def _s(x):
    return x.decode(errors="replace") if isinstance(x, bytes) else (x or "")


# ---------------------------------------------------------------- Isabelle

def logikey_theories():
    root = LOGIKEY / "ROOT"
    return re.findall(r"^\s{4}(\w+)\s*$", root.read_text(), flags=re.M) if root.exists() else []


def split_imports(s):
    return [t.strip('"') for t in re.findall(r'"[^"]+"|\S+', s)]


_SYMBOLS = None


def isabelle_symbols():
    global _SYMBOLS
    if _SYMBOLS is None:
        _SYMBOLS = {}
        exe = isabelle_bin()
        table = Path(exe).parent.parent / "etc" / "symbols" if exe else None
        if table and table.exists():
            for m in re.finditer(r"^(\\<[^>]+>)\s+code:\s*0x([0-9a-fA-F]+)", table.read_text(), flags=re.M):
                _SYMBOLS.setdefault(chr(int(m.group(2), 16)), m.group(1))
    return _SYMBOLS


def ascii_symbols(code):
    table = isabelle_symbols()
    return "".join(table.get(ch, ch) if ord(ch) > 127 else ch for ch in code)


def normalise_isabelle(code):
    steps = []
    c2 = re.sub(r"^\s*sledgehammer\b[^\n]*$", "", code, flags=re.M)
    if c2 != code:
        steps.append("removed sledgehammer commands")
    c3 = ascii_symbols(c2)
    if c3 != c2:
        steps.append("rewrote Unicode symbols to Isabelle \\<name> form")
    code, renames = isakeywords.rename(c3)
    if renames:  # model-declared names that are Isabelle keywords (e.g. proposition -> pr1)
        steps.append("renamed declared names that are Isabelle keywords: " +
                     ", ".join(f"{k} -> {v}" for k, v in renames.items()))
    lk = set(logikey_theories())
    m = re.search(r"^\s*theory\s+\S+\s+imports\s+(.*?)\s+begin\b", code, flags=re.S | re.M)
    raw = split_imports(m.group(1)) if m else ["Main"]
    if not m:
        steps.append("no theory header found: added `theory Item imports Main begin`")
    imps, bad = [], []
    for t in raw:
        base = t.split(".")[-1]
        if t in ("Main", "Complex_Main", "HOL.Main", "HOL.Complex_Main"):
            imps.append(t.split(".")[-1])
        elif t.startswith("HOL-Library."):
            imps.append(f'"{t}"')
        elif (t.startswith("LogiKEy.") or "." not in t) and base in lk:
            imps.append(f"LogiKEy.{base}")
        else:
            bad.append(t)
    header = "theory Item\n  imports " + " ".join(dict.fromkeys(imps or ["Main"])) + "\nbegin\n"
    body = code[m.end():] if m else code
    if not re.search(r"^\s*end\s*$\s*\Z", body, flags=re.M):
        body = body.rstrip() + "\n\nend\n"
        steps.append("appended missing final `end`")
    steps.append("renamed theory to Item (session-local name)")
    return header + body, imps, bad, steps


ISA_TL = threading.local()   # a worker thread may use its own copy of the Isabelle home (parallel builds)


def isa_env():
    env = dict(os.environ)
    env.pop("OPENROUTER_API_KEY", None)
    env["HOME"] = str(getattr(ISA_TL, "home", None) or ISA_HOME)
    return env


def check_isabelle_batch(items, timeout=900, jobs=2):
    """items: [(session_name, code)] -> {name: result}. One `isabelle build` for all; full logs kept."""
    t0, exe, out, todo = time.time(), isabelle_bin(), {}, []
    for name, code in items:
        original = code
        code, imps, bad, steps = normalise_isabelle(code)
        r = {"target": "isabelle", "imports": imps, "bad_imports": bad, "banned": banned(original, "isabelle"),
             "stats": stats(original, "isabelle"), "code_original": original, "code_checked": code,
             "normalisation": steps, "inlined": {}, "cmd": None, "returncode": None, "stdout": "", "stderr": "",
             "build_log": None, "keyword_renames": isakeywords.rename(ascii_symbols(original))[1]}
        if bad:
            out[name] = {**r, "status": "bad_import", "seconds": 0.0}
        else:
            out[name] = r
            todo.append((name, code))
    if not todo:
        return out
    if not exe:
        for n, _ in todo:
            out[n].update(status="not_run", stderr="isabelle not found (set ISABELLE_BIN)", seconds=0.0)
        return out
    with tempfile.TemporaryDirectory(dir=_tmp()) as d:
        for name, code in todo:
            (Path(d) / name).mkdir()
            (Path(d) / name / "Item.thy").write_text(code)
            (Path(d) / name / "ROOT").write_text(f"session {name} = LogiKEy +\n  theories Item\n")
        (Path(d) / "ROOTS").write_text("\n".join(n for n, _ in todo) + "\n")
        # ISA_THREADS caps the threads each Isabelle session may use (Isabelle's default is every core, so
        # ISA_PARALLEL builds alone do not bound CPU use). Unset keeps Isabelle's default.
        thr = ["-o", f"threads={os.environ['ISA_THREADS']}"] if os.environ.get("ISA_THREADS") else []
        cmd = [exe, "build", "-d", str(LOGIKEY), "-d", d, "-j", str(jobs), "-o", f"timeout={timeout}", *thr,
               *[n for n, _ in todo]]
        rc = None
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, env=isa_env(),
                               timeout=timeout * (len(todo) // max(1, jobs) + 1) + 900)
            so, se, rc = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as e:
            so, se = _s(e.stdout), _s(e.stderr) + "\n[harness] isabelle build TIMEOUT"
        log = so + se
        for n, _ in todo:
            finished = re.search(rf"^Finished {re.escape(n)}\b", log, flags=re.M)
            failed = re.search(rf"^{re.escape(n)} FAILED", log, flags=re.M)
            timed = re.search(rf"^{re.escape(n)}.*TIMEOUT", log, flags=re.M) or ("TIMEOUT" in log and not finished)
            if out[n]["banned"]:
                status = "banned"  # `compiled` below still records whether Isabelle accepted it
            elif finished and not failed:
                status = "ok"
            elif timed and not failed:
                status = "timeout"
            elif not failed:
                status = "infra_error"  # no per-session result at all: a harness/environment failure, not the model's
            else:
                status = "error"
            blog = session_log(exe, n)
            out[n].update(status=status, cmd=" ".join(cmd), returncode=rc, stdout=so, stderr=se, build_log=blog,
                          compiled=bool(finished and not failed), seconds=(time.time() - t0) / len(todo))
    return out


def session_log(exe, name):
    """All messages (errors, warnings, positions) of a session from the build database, Unicode output."""
    try:
        p = subprocess.run([exe, "build_log", "-U", "-v", name], capture_output=True, text=True, env=isa_env(),
                           timeout=300)
        return p.stdout + p.stderr
    except Exception as e:
        return f"[harness] build_log failed: {type(e).__name__}: {e}"


def _tmp():
    d = TMP / "isabelle"
    d.mkdir(parents=True, exist_ok=True)
    return str(d)


def check_one(name, target, code, lean_timeout=900, isabelle_timeout=900):
    if target == "lean":
        return check_lean(name, code, lean_timeout)
    return check_isabelle_batch([(name, code)], isabelle_timeout)[name]
