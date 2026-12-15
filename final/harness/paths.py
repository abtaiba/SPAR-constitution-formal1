"""Filesystem locations. Prover environments live in envs/ (built by envs/setup.sh)."""
import os
from pathlib import Path

DEC2 = Path(__file__).resolve().parent.parent
ENVS = Path(os.environ.get("DEC2_ENVS", DEC2 / "envs"))   # Lean 4.35 + Mathlib/CSLib, LogiKEy
LEAN_DIR = ENVS / "lean"
LOGIKEY = ENVS / "isabelle" / "LogiKEy"
ISA_HOME = Path(os.environ.get("DEC2_ISABELLE_HOME", ENVS / "isabelle" / "home"))
SHALLOW_LEAN = DEC2 / "harness" / "provers" / "lean_shallow" / "ShallowDeontic.lean"
PROMPTS = DEC2 / "harness" / "prompts"
SOURCES = DEC2 / "sources"
EXPERIMENTS = DEC2 / "experiments"
TMP = DEC2 / ".tmp"
GLOBAL_FAILURES = EXPERIMENTS / "failures.jsonl"     # append-only ledger across all runs
