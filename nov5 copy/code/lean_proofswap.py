"""Post-hoc diagnostic for result3.tex: re-check failed Lean candidates with only the closing proof tactic replaced.

    cd harness && .venv/bin/python ../nov1results/lean_proofswap.py runs/small_or_v3 ../nov1results/proofswap3.json
"""
import json, glob, re, sys, collections
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, ".")
from rtform.check import check_lean
run = sys.argv[1]
def swap(code, iid):
    names = [n for n in (iid, f"{iid}_guard", f"{iid}_witness", "State.coherent") if re.search(rf"def {re.escape(n)}\b", code)]
    tac = f"(by first | decide | simp [{', '.join(names)}] | (simp only [{', '.join(names)}]; decide))"
    return re.sub(r"\(?by decide\)?", tac, code)
jobs = []
for f in glob.glob(f"{run}/*/runs/pilot/cands/*__lean__*.json"):
    d = json.load(open(f))
    if d["cond"] in ("oracle",) or d["cond"].startswith("mut"): continue
    if d["check"]["status"] != "ok" and "failed to synthesize" in d["check"]["errors"]:
        jobs.append((d["cid"], d["cond"], swap(d["code"], d["item_id"])))
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(lambda j: (j[0], j[1], check_lean(j[2])), jobs))
c = collections.Counter()
for cid, cond, r in res:
    c[(cid.split("_")[0], r["status"] == "ok" and r["has_witness"])] += 1
print("failed-to-synthesize candidates:", len(jobs)); print(dict(c))
json.dump({cid: r["status"] for cid, _, r in res}, open(sys.argv[2], "w"), indent=0)
