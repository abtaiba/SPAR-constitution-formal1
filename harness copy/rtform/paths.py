"""Locations of the shared project files (schemas, sources, prelude), overridable by environment variables."""
import os
import sys
from pathlib import Path

HARNESS = Path(__file__).resolve().parent.parent
ROOT = Path(os.environ.get("RTFORM_ROOT", HARNESS.parent))
SCHEMAS = ROOT / "schemas"
V6 = ROOT / "v6"  # current norm schema (v0.6) and its examples
TOOLS = SCHEMAS / "tools"
ENV_FILE = Path(os.environ.get("RTFORM_ENV", SCHEMAS / "data.json"))
PDF = Path(os.environ.get("RTFORM_PDF", ROOT / "constitutions" / "claudes-constitution copy.pdf"))
MD = Path(os.environ.get("RTFORM_MD", ROOT / "constitutions" / "model_spec copy.md"))
PRELUDE = HARNESS / "prelude"
PROMPTS = HARNESS / "prompts"
DATASET = Path(os.environ.get("RTFORM_DATASET", ROOT / "dataset"))

if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
