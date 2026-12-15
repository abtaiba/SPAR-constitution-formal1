"""Build the LogiKEy session that formalizations may import (session LogiKEy, parent HOL-Library).

Copies a fixed set of LogiKEy deontic-logic embeddings from isabelle/LogiKEy-src into isabelle/LogiKEy, removes
`sledgehammer` calls (diagnostic only; they never close a goal), tries each theory on its own, keeps those that build
with this Isabelle, and writes ROOT plus theories.json (kept / dropped, for envs/versions.json).

    python3 make_logikey_session.py /Applications/Isabelle2025-2.app/bin/isabelle
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "isabelle" / "LogiKEy-src" / "Deontic-Logics"
OUT = HERE / "isabelle" / "LogiKEy"
# (file, description shown to the formaliser); IO1-IO4 need IO_LogicalBase, listed first
THEORIES = [
    ("sdl/SDL.thy", "Standard Deontic Logic (monadic O, Kripke semantics)"),
    ("ddl/CJ_DDL.thy", "Carmo and Jones dyadic deontic logic (conditional obligation O(B|A), actual/primary obligations)"),
    ("ddl/CJ_DDLplus.thy", "Carmo and Jones DDL with extended operators (Fuenmayor and Benzmueller)"),
    ("ddl/E.thy", "Aqvist's preference-based dyadic deontic logic, system E"),
    ("ddl/Lewis_DDL.thy", "Lewis' dyadic deontic logic"),
    ("cube-ddl-afp/DDLcube.thy", "the cube of preference-based dyadic deontic logics (Benzmueller and Parent 2024)"),
    ("IOL-algebraic/IO_LogicalBase.thy", "logical base for input/output logics"),
    ("IOL-algebraic/IO1.thy", "input/output logic out1"),
    ("IOL-algebraic/IO2.thy", "input/output logic out2"),
    ("IOL-algebraic/IO3.thy", "input/output logic out3"),
    ("IOL-algebraic/IO4.thy", "input/output logic out4"),
]


def clean(text):
    return re.sub(r"^\s*sledgehammer\b[^\n]*$", "", text, flags=re.M)


def deps(text):
    m = re.search(r"\bimports\b(.*?)\bbegin\b", re.sub(r"\(\*.*?\*\)", "", text, flags=re.S), flags=re.S)
    return [d for d in m.group(1).split() if d != "Main"] if m else []


def builds(isa, files, name, timeout=900):
    with tempfile.TemporaryDirectory() as d:
        for f in files:
            shutil.copy(f, Path(d) / f.name)
        (Path(d) / "ROOT").write_text(f'session {name} = "HOL-Library" +\n  theories\n'
                                     + "".join(f"    {f.stem}\n" for f in files))
        p = subprocess.run([isa, "build", "-d", d, "-o", f"timeout={timeout}", name], capture_output=True, text=True)
        return p.returncode == 0, (p.stdout + p.stderr)[-1500:]


def main(isa):
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    kept, dropped = [], {}
    for rel, desc in THEORIES:
        src = SRC / rel
        dst = OUT / src.name
        dst.write_text(clean(src.read_text()))
        need = [OUT / f"{t}.thy" for t in deps(dst.read_text())]
        if any(n.stem not in [k["theory"] for k in kept] for n in need):
            dropped[src.stem] = "a theory it imports was dropped"
            dst.unlink()
            continue
        ok, log = builds(isa, [*need, dst], f"Try_{src.stem}")
        print(f"{src.stem:16} {'ok' if ok else 'FAILED'}", flush=True)
        if ok:
            kept.append({"theory": src.stem, "file": rel, "description": desc})
        else:
            dropped[src.stem] = log
            dst.unlink()
    (OUT / "ROOT").write_text('session LogiKEy = "HOL-Library" +\n  theories\n' + "".join(f"    {k['theory']}\n" for k in kept))
    (OUT / "theories.json").write_text(json.dumps({"kept": kept, "dropped": dropped}, indent=1))
    ok, log = builds(isa, [OUT / f"{k['theory']}.thy" for k in kept], "LogiKEy_all")
    print("whole session", "ok" if ok else "FAILED\n" + log)


if __name__ == "__main__":
    main(sys.argv[1])
