# Source this before running:   . envs/activate.sh
# Every tool the experiment needs is project-local; nothing is written to ~/.elan, ~/.cache or ~/.isabelle.
#   Python  conda env at envs/conda          (python, pyyaml, pytest)
#   Lean    elan at envs/.elan (ELAN_HOME), Mathlib cache at envs/.cache
#   Isabelle  the installed /Applications/Isabelle2025-2.app, with its user home (heaps, logs) at envs/isabelle/home
B0_ENVS="$(cd "$(dirname "${BASH_SOURCE[0]:-${(%):-%x}}")" && pwd)"
export B0_ENVS
export ELAN_HOME="$B0_ENVS/.elan"
export XDG_CACHE_HOME="$B0_ENVS/.cache"
export MATHLIB_CACHE_DIR="$B0_ENVS/.cache/mathlib"
export B0_ISABELLE_HOME="$B0_ENVS/isabelle/home"      # passed as HOME to isabelle subprocesses only
export ISABELLE_BIN="${ISABELLE_BIN:-$(ls -d /Applications/Isabelle*.app/bin/isabelle 2>/dev/null | tail -1)}"
export PATH="$B0_ENVS/conda/bin:$ELAN_HOME/bin:$PATH"
