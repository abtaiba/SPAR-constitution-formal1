"""Hard critics: compile a theory in Lean 4 or Isabelle/HOL against the shared prelude.

Each check returns a dict: status ('ok' | 'error' | 'banned' | 'timeout' | 'not_run'), errors (str),
banned (list of disallowed constructs), has_witness (a *_nonvacuous theorem is present), seconds.
"""
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from . import paths

LEAN_BANNED = [r"\bsorry\b", r"\badmit\b", r"^\s*axiom\b", r"\bnative_decide\b", r"@\[implemented_by", r"\bunsafe\b"]
ISA_BANNED = [r"\bsorry\b", r"\boops\b", r"\baxiomatization\b", r"\bunfolding\s+sorry"]


def strip_fences(text):
    """Pull code out of a ```lean / ```isabelle block if the model wrapped it."""
    m = re.findall(r"```[a-zA-Z0-9_-]*\n(.*?)```", text, flags=re.S)
    return max(m, key=len).strip() + "\n" if m else text.strip() + "\n"


def banned(code, target):
    pats = LEAN_BANNED if target == "lean" else ISA_BANNED
    return [p for p in pats if re.search(p, code, flags=re.M)]


def lean_bin():
    return os.environ.get("LEAN_BIN") or shutil.which("lean") or str(Path.home() / ".elan/bin/lean")


def isabelle_bin():
    cands = [os.environ.get("ISABELLE_BIN"), shutil.which("isabelle"),
             *sorted(str(p) for p in Path("/Applications").glob("Isabelle*.app/bin/isabelle")),
             *sorted(str(p) for p in Path.home().glob("Isabelle*/bin/isabelle"))]
    return next((c for c in cands if c and Path(c).exists()), None)


def check_lean(code, timeout=120, workdir=None):
    t0 = time.time()
    code = re.sub(r"^\s*import\s+.*$", "", code, flags=re.M)  # everything a theory needs is in the prelude
    bad = banned(code, "lean")
    res = {"target": "lean", "banned": bad, "has_witness": bool(re.search(r"theorem\s+\w*nonvacuous", code))}
    full = (paths.PRELUDE / "NormLogic.lean").read_text() + "\n" + code
    with tempfile.TemporaryDirectory(dir=workdir) as d:
        f = Path(d) / "Item.lean"
        f.write_text(full)
        try:
            p = subprocess.run([lean_bin(), str(f)], capture_output=True, text=True, timeout=timeout, cwd=paths.HARNESS)
        except subprocess.TimeoutExpired:
            return {**res, "status": "timeout", "errors": f"lean timed out after {timeout}s", "seconds": time.time() - t0}
        except FileNotFoundError:
            return {**res, "status": "not_run", "errors": "lean not found", "seconds": 0}
    offset = (paths.PRELUDE / "NormLogic.lean").read_text().count("\n") + 1
    errs = shift_lean_lines(p.stdout + p.stderr, offset)
    ok = p.returncode == 0 and "error" not in errs
    status = "ok" if ok and not bad else ("banned" if ok else "error")
    return {**res, "status": status, "errors": errs.strip()[:4000], "seconds": time.time() - t0}


def shift_lean_lines(msg, offset):
    """Report line numbers relative to the item theory, not the concatenated file."""
    return re.sub(r"Item\.lean:(\d+):(\d+)", lambda m: f"line {int(m.group(1)) - offset}:{m.group(2)}", msg)


def isa_session_dir(base, items):
    """Write a NormLogic base session plus one session per (name, code) into base; return session names."""
    base = Path(base)
    (base / "NormLogic").mkdir(parents=True, exist_ok=True)
    shutil.copy(paths.PRELUDE / "NormLogic.thy", base / "NormLogic" / "NormLogic.thy")
    (base / "NormLogic" / "ROOT").write_text("session NormLogic = HOL +\n  theories NormLogic\n")
    names = []
    for name, code in items:
        d = base / name
        d.mkdir(exist_ok=True)
        code = normalise_isa_header(code)
        (d / "Item.thy").write_text(code)
        (d / "ROOT").write_text(f"session {name} = NormLogic +\n  theories Item\n")
        names.append(name)
    (base / "ROOTS").write_text("\n".join(["NormLogic", *names]) + "\n")
    return names


def normalise_isa_header(code):
    """Force 'theory Item imports NormLogic.NormLogic begin' so every candidate builds in its own session."""
    code = re.sub(r"^\s*theory\s+\S+\s*\n?\s*imports[^\n]*?\n?\s*begin", "theory Item\n  imports NormLogic.NormLogic\nbegin",
                  code, count=1, flags=re.S | re.M)
    if not re.search(r"^\s*theory\s+Item", code, flags=re.M):
        code = "theory Item\n  imports NormLogic.NormLogic\nbegin\n\n" + code
    if not re.search(r"^\s*end\s*$", code, flags=re.M):
        code += "\nend\n"
    return code


def check_isabelle_batch(items, timeout=300, jobs=4, workdir=None):
    """items: list of (session_name, code). Builds them in one isabelle run; returns {name: result}."""
    t0 = time.time()
    exe = isabelle_bin()
    out = {}
    for name, code in items:
        out[name] = {"target": "isabelle", "banned": banned(code, "isabelle"),
                     "has_witness": bool(re.search(r"theorem\s+\w*nonvacuous", code))}
    if not exe:
        return {n: {**r, "status": "not_run", "errors": "isabelle not found (set ISABELLE_BIN)", "seconds": 0} for n, r in out.items()}
    with tempfile.TemporaryDirectory(dir=workdir) as d:
        names = isa_session_dir(d, items)
        cmd = [exe, "build", "-d", d, "-j", str(jobs), "-o", f"timeout={timeout}", *names]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout * max(1, len(names) // jobs + 1) + 300)
            log = p.stdout + p.stderr
        except subprocess.TimeoutExpired as e:
            log = (e.stdout or "") if isinstance(e.stdout, str) else ""
            log += "\nTIMEOUT"
        for n in names:
            failed = re.search(rf"^{re.escape(n)} FAILED", log, flags=re.M) or re.search(rf"Unfinished session\(s\):.*\b{re.escape(n)}\b", log)
            finished = re.search(rf"^Finished {re.escape(n)}\b", log, flags=re.M)
            errs = session_errors(exe, n, d, log) if failed else ""
            if finished and not failed:
                status = "ok" if not out[n]["banned"] else "banned"
            elif "TIMEOUT" in log and not failed:
                status = "timeout"
            else:
                status = "error"
            out[n].update(status=status, errors=errs[:4000], seconds=(time.time() - t0) / max(1, len(names)))
    return out


def session_errors(exe, name, d, log=""):
    """The error messages of a failed session: the '***' lines that 'isabelle build' prints after '<name> FAILED',
    else 'isabelle build_log -H Error <name>'."""
    m = re.search(rf"^{re.escape(name)} FAILED[^\n]*\n((?:\*\*\*[^\n]*\n?)+)", log, flags=re.M)
    if m:
        return re.sub(r"\(line (\d+) of \"[^\"]*\"\)", r"(line \1)", m.group(1)).strip()
    try:
        p = subprocess.run([exe, "build_log", "-H", "Error", name], capture_output=True, text=True, timeout=60)
        txt = p.stdout.strip()
        if txt:
            return txt
    except Exception:
        pass
    return "build failed (no detailed log available)"


def check_isabelle(code, timeout=300, workdir=None, name="Item_single"):
    return check_isabelle_batch([(name, code)], timeout=timeout, jobs=1, workdir=workdir)[name]


def check(code, target, **kw):
    return check_lean(code, **kw) if target == "lean" else check_isabelle(code, **kw)
