#!/usr/bin/env bash
# Final run. Results, logs and write-ups go to finaldec13/. The OpenRouter key is typed ONCE (hidden input),
# kept in this process's environment only, and never written to disk.
#
#   ./run_final.sh balance                 key check + OpenRouter balance + dec2 spend; no model calls
#   ./run_final.sh rehearse                every stage offline with stand-in models (no key, no cost; not evidence)
#   ./run_final.sh <stage> [<stage> ...]   run stages in the order given, e.g.  ./run_final.sh smoke difficulty
#   ./run_final.sh all                     every paid stage in the recommended order, then analyze
#   ./run_final.sh analyze                 tables + report + PDF from whatever has run (free)
#   DEADLINE=8 ./run_final.sh main         no new job starts after 8 hours (jobs in progress finish); resumable
#
# Paid stages, in order (hard caps in USD; total cap $280 over ALL dec2 runs incl. the $1.04 spent):
#   smoke 2 | difficulty 5 | reference 8 | main 179 | ladder 20 | sol_rest 30
#   claude_smoke 10 | claude_t1 60 | claude_ms 110 | claude_ladder 45       
#   t3_tags 3    deontic-feature tags for every document sentence (3 voters; no formalizer calls)
#   ladder_docs 40  the aid ladder (library, schema) on every document chunk (Qwen, Lean + Isabelle)
#   bt_judge 20  back-translation (phi-4) + LLM judge (Gemini Flash) on every accepted formalization of main, sol_rest,
#                claude_t1, claude_ms; no formalizer calls; run it LAST (after the claude stages)
#   claude_* = Claude Sonnet 5.5 on T1 (Sol's 28 items + the ladder's 50 = 58, x 2 provers), the Model Spec (31 chunks
#          x 2 provers) and the aid ladder (as Qwen's). NEVER Claude's Constitution: main.check_assignment aborts
#          any stage that would. Run them one at a time:  ./run_final.sh claude_smoke  (then check), ...
#   sol_rest = GPT-6.2-sol on the rest of Claude's Constitution (18 chunks, Lean + Isabelle), completing the document
#   main = T1 (70 synthetic items; Sol on 28) and the documents' first 20 pages, interleaved, then the rest of
#          the documents; 7 cold techniques; Lean + Isabelle
set -uo pipefail
cd "$(dirname "$0")"
DEC2="$PWD"
PY="${PY:-$DEC2/envs/conda/bin/python}"
[ -x "$PY" ] || { echo "Python env not found at $PY"; exit 1; }
export PATH="/Library/TeX/texbin:$PATH"
export ISABELLE_BIN="${ISABELLE_BIN:-$(ls -d /Applications/Isabelle*.app/bin/isabelle 2>/dev/null | tail -1)}"
[ -n "$ISABELLE_BIN" ] || { echo "Isabelle not found; set ISABELLE_BIN"; exit 1; }
TOTAL=280
ORDER=(smoke difficulty reference main ladder sol_rest t3_tags ladder_docs claude_smoke claude_t1 claude_ms claude_ladder bt_judge)
WORKERS="${WORKERS:-16}"
DEADLINE="${DEADLINE:-}"
HIST="$DEC2/finaldec13/run_history.jsonl"
mkdir -p "$DEC2/finaldec13"

cap_of() { "$PY" -c "from finalexp.config import CAPS; print(CAPS['$1'])"; }

[ $# -ge 1 ] || { sed -n '2,18p' "$0"; exit 2; }
if [ "$1" = rehearse ]; then
  for st in prepare "${ORDER[@]}" analyze; do
    echo "==== rehearse $st (stub) ===="
    "$PY" -m finalexp.main "$st" --stub --workers "$WORKERS" || { echo "rehearsal failed at $st"; exit 1; }
  done
  echo "Rehearsal OK. Stub results (not evidence): finaldec13/stub/writeup/report.md"; exit 0
fi
if [ "$1" = analyze ]; then "$PY" -m finalexp.main analyze; exit $?; fi
if [ "$1" = all ]; then set -- "${ORDER[@]}"; fi
if [ "$1" != balance ]; then
  for st in "$@"; do
    case " ${ORDER[*]} " in *" $st "*) ;; *) echo "unknown stage: $st (choose from: ${ORDER[*]})"; exit 2 ;; esac
  done
fi

"$PY" -m finalexp.main prepare >/dev/null || { echo "prepare failed"; exit 1; }
echo "Total cap: \$$TOTAL over all dec2 runs."
DEC2_BUDGET_USD="$TOTAL" "$PY" -c "from harness import budget; print('  dec2 ' + budget.status())"
if [ "$1" != balance ]; then
  for st in "$@"; do echo "  stage $st: cap \$$(cap_of "$st")"; done
fi

if [ -z "${OPENROUTER_API_KEY:-}" ]; then
  read -rs -p "OpenRouter API key (input hidden): " OPENROUTER_API_KEY; echo
fi
export OPENROUTER_API_KEY
"$PY" -c "from harness.keys import verify_key, clean; import os; verify_key(clean(os.environ['OPENROUTER_API_KEY']))" || exit 1
if [ "$1" = balance ]; then unset OPENROUTER_API_KEY; exit 0; fi
read -r -p "Run these stages now? [y/N] " ok
case "$ok" in y|Y|yes) ;; *) echo "Nothing was run."; unset OPENROUTER_API_KEY; exit 0 ;; esac

for st in "$@"; do
  t0=$(date +%s)
  echo; echo "==== $st (cap \$$(cap_of "$st")) ===="
  DEC2_STAGE="final_$st" DEC2_STAGE_CAP_USD="$(cap_of "$st")" DEC2_BUDGET_USD="$TOTAL" \
    "$PY" -m finalexp.main "$st" --workers "$WORKERS" ${DEADLINE:+--deadline "$DEADLINE"}
  rc=$?
  printf '{"ts": "%s", "stage": "%s", "exit": %s, "seconds": %s}\n' "$(date -u +%FT%TZ)" "$st" "$rc" "$(( $(date +%s) - t0 ))" >> "$HIST"
  [ $rc -eq 0 ] || { echo "stage $st failed (exit $rc); see finaldec13/runs/$st/failures.jsonl"; break; }
done
unset OPENROUTER_API_KEY
"$PY" -m finalexp.main analyze
echo; echo "Done. Report: finaldec13/writeup/report.md   PDF: finaldec13/writeup/finaldec13.pdf"
