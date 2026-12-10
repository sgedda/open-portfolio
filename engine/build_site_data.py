#!/usr/bin/env python3
"""Generate static JSON for the Astro site (derived numbers only)."""
import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from config import load_portfolio

OUT = os.path.join(HERE, "..", "site", "public", "data")


def read_csv(path):
    if not os.path.exists(path):
        return []
    return list(csv.DictReader(open(path)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--portfolio", default="open-portfolio")
    a = ap.parse_args()
    cfg = load_portfolio(a.portfolio)
    os.makedirs(OUT, exist_ok=True)
    ld = os.path.join(cfg["_dir"], "ledger")
    trades = read_csv(os.path.join(ld, "trades.csv"))
    snaps = read_csv(os.path.join(ld, "snapshots.csv"))
    flows = read_csv(os.path.join(ld, "cash_flows.csv"))

    total = [s for s in snaps if s.get("row_type") == "TOTAL"]
    bench = [s for s in snaps if s.get("row_type") == "BENCHMARK"]
    positions = [s for s in snaps if s.get("row_type") in ("POSITION", "RESERVE")]

    meta = dict(
        name=cfg["portfolio"]["name"],
        version=cfg["portfolio"].get("version", "2.2"),
        base_currency=cfg["portfolio"]["base_currency"],
        benchmark=cfg["benchmark"]["name"],
        adjustable=cfg.get("adjustable", {}),
    )

    json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=2)
    json.dump(trades, open(os.path.join(OUT, "trades.json"), "w"), indent=2)
    json.dump(
        dict(positions=positions, total=total[-1] if total else {}, benchmark=bench[-1] if bench else {}, cash_flows=flows),
        open(os.path.join(OUT, "snapshot.json"), "w"),
        indent=2,
    )

    theses_dir = os.path.join(cfg["_dir"], "theses")
    theses = []
    for fn in sorted(os.listdir(theses_dir)):
        if fn.endswith(".md") and fn != "README.md":
            theses.append(dict(slug=fn.replace(".md", ""), title=fn.replace(".md", "").replace("-", " "), path=f"theses/{fn}"))
    json.dump(theses, open(os.path.join(OUT, "theses.json"), "w"), indent=2)

    if os.environ.get("OP_SKIP_FETCH") != "1":
        try:
            import adjust

            grid = {}
            for p in cfg.get("adjustable", {}).get("params", []):
                pid = p["id"]
                grid[pid] = {}
                step = p["step"]
                v = float(p["min"])
                while v <= float(p["max"]) + 1e-9:
                    v = round(v, 6)
                    key = str(round(v, 4))
                    if pid in ("btc_weight", "ai_theme_shift", "monthly_contribution"):
                        vkey = str(int(round(v)))
                    else:
                        vkey = key
                    grid[pid][vkey] = adjust.whatif(cfg, {pid: v})
                    v = round(v + float(step), 6)
            json.dump(grid, open(os.path.join(OUT, "adjust_grid.json"), "w"), indent=0, default=str)
        except Exception as e:
            json.dump({"error": str(e)}, open(os.path.join(OUT, "adjust_grid.json"), "w"))
    elif not os.path.exists(os.path.join(OUT, "adjust_grid.json")):
        json.dump({"note": "Run build without OP_SKIP_FETCH locally to generate adjust grid"}, open(os.path.join(OUT, "adjust_grid.json"), "w"))

    print("wrote", OUT)


if __name__ == "__main__":
    main()