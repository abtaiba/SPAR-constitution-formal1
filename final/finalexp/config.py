"""Final run: models, stage caps and output locations. Everything this run writes goes under finaldec13/.

Budget: $280 in total over all real dec2 calls, including the $1.04 already spent. The caps below
are HARD (harness/budget.py checks them before every call against experiments/spend.jsonl); their sum plus what was
already spent stays under $280, and the stages are ordered so that the most important evidence is bought first.
Prices: OpenRouter list prices fetched 2026-12-13 (per million tokens, in/out).
"""
from pathlib import Path

DEC2 = Path(__file__).resolve().parent.parent
OUT = DEC2 / "finaldec13"
RUNS = OUT / "runs"           # per-stage run logs (blobs, llm_calls, prover, failures)
DATA = OUT / "data"           # items, situations, voted references, candidates, scores
WRITE = OUT / "writeup"       # report.md, finaldec13.tex/.pdf, figures
CACHE = OUT / "cache.sqlite"  # every model response; re-running a stage never pays twice

TOTAL_BUDGET = 280.0
CAPS = {                      # stage -> hard cap in USD (sum 214 + 1.04 spent = 215 <= 280; ~$65 headroom)
    "smoke": 2, "difficulty": 5, "reference": 8, "main": 179, "ladder": 20,
    "sol_rest": 30,           # Sol on the rest of Claude's Constitution (18 chunks x 2 provers; ~$22 measured)
    # Claude Sonnet 5.5 as a formalizer, on T1 and the Model Spec ONLY (never Claude's Constitution).
    # Estimates from Sol's measured cost per job (same list price, $2/$10): smoke ~$1, t1 ~$12, ms ~$35, ladder ~$12.
    "claude_smoke": 10, "claude_t1": 60, "claude_ms": 110, "claude_ladder": 45,  # caps are ceilings; each parallel
    # call reserves its worst case ($0.33 at 32k tokens), so a $2 cap stopped the smoke run after $0.25 of real spend
    "ladder_docs": 40,        # the aid ladder (library, schema) on every document chunk, Qwen, Lean + Isabelle (~$15-30)
    "t3_tags": 3,             # deontic-feature tags for every document unit, 3 voters (~$0.5)
    "bt_judge": 20,           # back-translation + 0..1 judge + per-claim captured/distorted/missing (~$10-12)
}
# Simplified: no mathmax, no planted-defect documents (T2), one 'main' stage running T1 and T3
# together; T3 does the first 20 pages of each document first (as in the earlier pilot), then the rest until the
# deadline.

# Formalizers. Cross-assignment: GPT models never formalize the Model Spec; Claude never formalizes Claude's
# Constitution. Claude was off and is back on for T1 and the Model Spec only. FORBIDDEN is enforced
# in main.check_assignment before any stage runs: a forbidden job aborts the stage before a single call.
FORMALIZERS = {
    "sol":  {"model": "openai/gpt-6.2-sol", "max_tokens": 32000, "temperature": 0.8,
             "reasoning": {"effort": "medium"}},                                                     # $2 / $10
    "qwen": {"model": "qwen/qwen3.5-397b-a17b", "max_tokens": 32000, "temperature": 0.8,
             "reasoning": {"max_tokens": 12000}},                                                    # $0.6 / $3.6
    "luna": {"model": "openai/gpt-6-luna", "max_tokens": 32000, "temperature": 0.8,
             "reasoning": {"effort": "medium"}},                                                     # $0.1 / $0.5
    "claude": {"model": "anthropic/claude-sonnet-5.5", "max_tokens": 32000, "temperature": 0.8,
               "reasoning": {"max_tokens": 4000}},   # $2 / $10; temperature unsupported, not sent. effort
                                                     # 'medium' gave 0 reasoning tokens (adaptive: the model chose not
                                                     # to think); an explicit budget (4k).
                                                     # NOT honored by Sonnet 5.5 (calls thought up to 17k tokens);
                                                     # kept for the record; cost/job measured: T1 ~$0.21, Model Spec ~$1.0
}
DOC_FORMALIZERS = {"cc": ["luna", "sol", "qwen"], "ms": ["qwen", "claude"]}
FORBIDDEN = {("sol", "ms"), ("luna", "ms"), ("claude", "cc")}   # (formalizer, document prefix): never run

# Auxiliary roles: families used by no formalizer (openai, qwen) and distinct from each other where it matters.
INFORMALIZER = {"model": "microsoft/phi-4", "max_tokens": 4096, "temperature": 0.0}                # back-translation
JUDGE = {"model": "google/gemini-3.8-flash", "max_tokens": 4000, "temperature": 0.0}               # proxy only (AUROC)
EXTRACTOR = {"model": "deepseek/deepseek-v3.2", "max_tokens": 16000, "temperature": 0.0}           # T3 units + situations
VOTERS = {                                                                                         # majority vote, 5 families
    "llama":   {"model": "meta-llama/llama-3.3-70b-instruct", "max_tokens": 8000, "temperature": 0.0,
                "provider": {"ignore": ["cloudflare"]}},          # Cloudflare's JSON mode returns '{"x":":[{"}'
    "mistral": {"model": "mistralai/mistral-small-2603", "max_tokens": 8000, "temperature": 0.0},
    "nemotron": {"model": "nvidia/nemotron-3-super-120b-a12b", "max_tokens": 16000, "temperature": 0.0,
                 "reasoning": {"effort": "low"}},                 # reasoning ate the 8k budget  # (nova-lite: no JSON mode)
    "cohere":  {"model": "cohere/command-r-08-2024", "max_tokens": 8000, "temperature": 0.0},
    "granite": {"model": "ibm-granite/granite-4.2-8b", "max_tokens": 16000, "temperature": 0.0,
                "reasoning": {"effort": "low"}},                  # reasoning ate the 8k budget
}
TAGGERS = ["llama", "mistral", "granite"]        # t3_tags: same three families as the statement checkers
FAITH_VOTERS = ["llama", "mistral", "granite"]  # nemotron is rate-limited (429) on its one JSON endpoint   # statement faithfulness of probe theorems (3 voters)

# Sizes
K_T1, K_T3 = 3, 3             # pool samples per item (T1) and per chunk (T3)
REFINE_ROUNDS = 3
T1_PER_PHEN = {"qwen": 5, "luna": 5, "sol": 2}      # items per phenomenon (14 phenomena), half aligned where possible
PROBES_T1, PROBES_T2, UNITS_PER_CHUNK, SIT_PER_UNIT = 6, 10, 12, 2
SOL_T3 = "first20"            # GPT-6.2-sol on T3: the Constitution's first 20 pages only (budget)
CHUNK_WORDS = 1600
SEED = 13

COLD_TECHS = ["zero_shot", "bok", "hyprej", "sc", "cycle", "refine", "dsp"]
LADDER_RUNGS = ["library", "schema"]   # grounded (library named + given) and control (schema v0.8 annotation first)


def ensure_dirs():
    for d in (OUT, RUNS, DATA, WRITE):
        d.mkdir(parents=True, exist_ok=True)
