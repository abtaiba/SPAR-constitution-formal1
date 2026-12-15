#!/bin/sh
# One-off: build the project-local environments the experiment needs. Nothing is installed outside envs/.
#   sh envs/setup.sh            # everything
#   sh envs/setup.sh python     # conda env at envs/conda (python 3.11, pyyaml, pytest)
#   sh envs/setup.sh lean       # elan at envs/.elan; Mathlib v4.35.0 + CSLib + Foundation in envs/lean (slow first time)
#   sh envs/setup.sh isabelle   # LogiKEy session for the installed /Applications/Isabelle2025-2.app, user home envs/isabelle/home
set -e
cd "$(dirname "$0")"
WHAT=${1:-all}
. ./activate.sh
LOGIKEY_REV=75cccf255ff1ce53a1c13f5244f4c1c24f18d4ce

if [ "$WHAT" = all ] || [ "$WHAT" = python ]; then
  [ -x conda/bin/python ] || conda create -y -q -p "$B0_ENVS/conda" python=3.11 pyyaml pytest
fi

if [ "$WHAT" = all ] || [ "$WHAT" = lean ]; then
  if [ ! -x "$ELAN_HOME/bin/elan" ]; then
    curl -sSfL https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y --no-modify-path --default-toolchain none
  fi
  cd lean
  lake update
  lake exe cache get
  lake build Cslib Foundation
  cd ..
fi

if [ "$WHAT" = all ] || [ "$WHAT" = isabelle ]; then
  [ -d isabelle/LogiKEy-src ] || git clone -q https://github.com/cbenzmueller/LogiKEy isabelle/LogiKEy-src
  git -C isabelle/LogiKEy-src checkout -q $LOGIKEY_REV
  HOME="$B0_ISABELLE_HOME" python make_logikey_session.py "$ISABELLE_BIN"
fi

python - <<'PY'
import json, subprocess, pathlib
envs = pathlib.Path(".")
v = {}
man = envs / "lean" / "lake-manifest.json"
if man.exists():
    v["lean_toolchain"] = (envs / "lean" / "lean-toolchain").read_text().strip()
    v["lean_packages"] = {p["name"]: p.get("rev") for p in json.loads(man.read_text())["packages"]}
src = envs / "isabelle" / "LogiKEy-src"
if src.exists():
    v["logikey_rev"] = subprocess.run(["git", "-C", str(src), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
built = envs / "isabelle" / "LogiKEy" / "theories.json"
if built.exists():
    t = json.loads(built.read_text())
    v["logikey_theories"] = [k["theory"] for k in t["kept"]]
    v["logikey_dropped"] = sorted(t["dropped"])
v["isabelle"] = subprocess.run(["sh", "-c", 'basename "$(dirname "$(dirname "$ISABELLE_BIN")")"'], capture_output=True, text=True).stdout.strip()
(envs / "versions.json").write_text(json.dumps(v, indent=1))
print("wrote envs/versions.json")
PY
