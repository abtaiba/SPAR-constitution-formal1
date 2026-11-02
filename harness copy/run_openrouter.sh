#!/bin/sh
# The whole pipeline from the terminal, with OpenRouter for every model call and the provers on this machine.
#
#   export OPENROUTER_API_KEY=sk-or-...        # once per terminal session
#   sh run_openrouter.sh                       # small run: 20 chunks per document, 10 gold items per document
#   SIZE=full sh run_openrouter.sh             # everything: all chunks, 40 gold items per document
#   ISABELLE=1 sh run_openrouter.sh            # also check with Isabelle (slower)
#
# Every model response is cached, so re-running after an interruption continues where it stopped.
# The gold set here is reviewer-accepted (finalize --trust-reviewer), not human-decided: treat results as a pilot.
set -e
cd "$(dirname "$0")"
: "${OPENROUTER_API_KEY:?Set it first: export OPENROUTER_API_KEY=sk-or-...}"
PY=.venv/bin/python
SIZE=${SIZE:-small}
if [ "$SIZE" = full ]; then LIMIT=0; PER_DOC=40; FEWSHOT=5; RUN=or_pilot
else LIMIT=20; PER_DOC=10; FEWSHOT=2; RUN=or_pilot_small; fi
TARGETS="[lean]"; [ -n "$ISABELLE" ] && TARGETS="[lean,isabelle]"

step() { printf '\n=== %s (%s) ===\n' "$1" "$(date +%H:%M:%S)"; }

step "0. check that every configured model is offered"
$PY -m rtform.models check configs/or_extract.yaml configs/or_review.yaml configs/or_pilot.yaml

step "1. clean and split the documents (no model)"
$PY -m rtform.dataset.segment

step "2. extract: triage, then annotation"
$PY -m rtform.dataset.extract configs/or_extract.yaml --set limit=$LIMIT

step "3. sample the gold pilot"
$PY -m rtform.dataset.gold sample --per-doc $PER_DOC --fewshot $FEWSHOT

step "4. review the sample, then finalize with the reviewer's verdicts"
$PY -m rtform.dataset.gold review configs/or_review.yaml
$PY -m rtform.dataset.gold finalize --trust-reviewer

step "5. oracle: every gold annotation compiles"
.venv/bin/rtform oracle ../dataset/out/claude_v06_gold.json --targets lean
.venv/bin/rtform oracle ../dataset/out/model_spec_v06_gold.json --targets lean

step "6. round-trip experiment"
.venv/bin/rtform run configs/or_pilot.yaml --stages formalise,backtranslate,compare,report \
  --set run_id=$RUN --set "targets=$TARGETS"

step "done"
echo "report: $(pwd)/runs/$RUN/report.md"
echo "table:  $(pwd)/runs/$RUN/results.csv"
