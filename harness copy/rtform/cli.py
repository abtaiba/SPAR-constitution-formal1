"""Command line: rtform run CONFIG [--stages formalise,backtranslate,...] | rtform oracle ITEMS OUTDIR

  rtform run configs/smoke.yaml
  rtform run configs/colab_pilot.yaml --stages formalise
  rtform oracle ../dataset/out/items.jsonl out/      # compile + check every gold item (sanity test)
"""
import argparse
import json
from pathlib import Path

import yaml


def main():
    ap = argparse.ArgumentParser(prog="rtform")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("config")
    r.add_argument("--stages")
    r.add_argument("--set", action="append", default=[], help="override a config key, e.g. --set limit=5")
    o = sub.add_parser("oracle")
    o.add_argument("items")
    o.add_argument("--targets", default="lean,isabelle")
    a = ap.parse_args()

    if a.cmd == "run":
        from .pipeline import run
        cfg = yaml.safe_load(Path(a.config).read_text())
        for kv in a.set:
            k, v = kv.split("=", 1)
            cfg[k] = yaml.safe_load(v)
        harness = Path(a.config).resolve().parent.parent
        cfg.setdefault("base_dir", str(harness))
        run(cfg, stages=a.stages.split(",") if a.stages else None, root=Path(cfg.get("runs_dir", harness / "runs")))
    elif a.cmd == "oracle":
        from . import check
        from .env import load_env
        from .items import load_items
        from .oracle import OracleError, compile_record
        env = load_env()
        states = {s["id"]: s for s in env["states"]}
        targets = a.targets.split(",")
        isa, bad = [], 0
        for it in load_items(a.items):
            try:
                out = compile_record(it["record"], it["kind"], it["name"], env, states)
            except OracleError as e:
                print(f"{it['item_id']:14} oracle_error {e}")
                bad += 1
                continue
            if "lean" in targets:
                res = check.check_lean(out["lean"])
                print(f"{it['item_id']:14} lean {res['status']} witness={out['witness']['found']}")
                bad += res["status"] != "ok"
            if "isabelle" in targets:
                isa.append((it["name"], out["isabelle"]))
        if isa:
            for n, res in check.check_isabelle_batch(isa).items():
                print(f"{n:14} isabelle {res['status']}")
                bad += res["status"] != "ok"
        print(json.dumps({"failures": bad}))


if __name__ == "__main__":
    main()
