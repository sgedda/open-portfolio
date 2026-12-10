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
from universe_export import load_universe_csv

OUT = os.path.join(HERE, "..", "site", "public", "data")

GLOSSARY = {
    "TWR": "Time-weighted return: how the strategy performed, ignoring when you added money (chain of daily returns).",
    "XIRR": "Money-weighted return (IRR): the annualised return that matches your deposits and the current value.",
    "drawdown trigger": "Volatility-scaled drop level: how far an ETF must fall from its 52-week high before a tranche buy fires.",
    "tranche": "A slice of a buy, fired in steps when losses are large — never the full amount at once.",
    "overflow": "Extra sleeve in the cheapest-valued small-cap regions when the reserve is full.",
    "valuation dial": "Invested share (50–95%) set by how expensive each region is vs its own history.",
}


def read_csv(path):
    if not os.path.exists(path):
        return []
    return list(csv.DictReader(open(path)))


def snapshot_as_of(total_rows):
    if not total_rows:
        return None
    return total_rows[-1].get("snapshot_date") or None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--portfolio", default="open-portfolio")
    ap.add_argument("--regenerate-adjust-grid", action="store_true", help="overwrite adjust_grid.json (requires local price cache)")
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
    as_of = snapshot_as_of(total)

    instruments = load_universe_csv(os.path.join(cfg["_dir"], "universe.csv"))
    # Map engine bench id
    b = cfg["benchmark"]
    instruments["BENCH"] = {
        "id": "BENCH",
        "role": "benchmark",
        "role_label": "Benchmark (comparison only)",
        "theme": "Benchmark",
        "name": b["name"],
        "isin": b.get("isin", instruments.get("ACWI", {}).get("isin", "")),
        "ticker": b.get("id", "ACWI"),
        "exchange": "Xetra",
        "currency": b.get("currency", "EUR"),
        "issuer": instruments.get("ACWI", {}).get("issuer", "iShares (BlackRock)"),
        "holds_plain_en": instruments.get("ACWI", {}).get("holds_plain_en", ""),
        "yahoo_symbol": b["yahoo_symbol"],
    }

    meta = dict(
        name=cfg["portfolio"]["name"],
        version=cfg["portfolio"].get("version", "2.2"),
        base_currency=cfg["portfolio"]["base_currency"],
        benchmark=cfg["benchmark"]["name"],
        as_of_date=as_of,
        glossary=GLOSSARY,
        adjustable=cfg.get("adjustable", {}),
    )

    json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=2)
    json.dump(instruments, open(os.path.join(OUT, "instruments.json"), "w"), indent=2)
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

    grid_path = os.path.join(OUT, "adjust_grid.json")
    skip_grid = os.environ.get("OP_SKIP_FETCH") == "1" and not a.regenerate_adjust_grid
    if skip_grid:
        if not os.path.exists(grid_path):
            json.dump(
                {"note": "Committed adjust_grid.json missing; run build_site_data with --regenerate-adjust-grid locally."},
                open(grid_path, "w"),
            )
    else:
        if not as_of:
            json.dump({"error": "No ledger snapshot date; cannot pin adjust grid."}, open(grid_path, "w"))
        else:
            try:
                import adjust

                grid = {"as_of_date": as_of}
                for p in cfg.get("adjustable", {}).get("params", []):
                    pid = p["id"]
                    grid[pid] = {}
                    v = float(p["min"])
                    while v <= float(p["max"]) + 1e-9:
                        v = round(v, 6)
                        vkey = str(int(round(v))) if pid in ("btc_weight", "ai_theme_shift", "monthly_contribution") else str(round(v, 4))
                        grid[pid][vkey] = adjust.whatif(cfg, {pid: v}, as_of_date=as_of)
                        v = round(v + float(p["step"]), 6)
                json.dump(grid, open(grid_path, "w"), indent=0, default=str)
            except Exception as e:
                json.dump({"error": str(e), "as_of_date": as_of}, open(grid_path, "w"))

    print("wrote", OUT, "as_of", as_of)


if __name__ == "__main__":
    main()