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

from meta_site import ADJUSTABLE_LABEL_OVERRIDES, GLOSSARY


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

    adjustable = dict(cfg.get("adjustable") or {})
    params = []
    for p in adjustable.get("params") or []:
        row = dict(p)
        ov = ADJUSTABLE_LABEL_OVERRIDES.get(row.get("id") or "")
        if ov:
            row.update(ov)
        params.append(row)
    adjustable["params"] = params

    meta = dict(
        name=cfg["portfolio"]["name"],
        version=cfg["portfolio"].get("version", "2.2"),
        base_currency=cfg["portfolio"]["base_currency"],
        benchmark=cfg["benchmark"]["name"],
        as_of_date=as_of,
        glossary=GLOSSARY,
        adjustable=adjustable,
    )

    meta_path = os.path.join(OUT, "meta.json")
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")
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
            print("ERROR: committed adjust_grid.json missing; run build_site_data with --regenerate-adjust-grid locally.", file=sys.stderr)
            sys.exit(1)
    else:
        if not as_of:
            print("ERROR: no ledger snapshot date; cannot regenerate adjust_grid.json.", file=sys.stderr)
            sys.exit(1)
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
            if os.path.exists(grid_path):
                print(
                    "ERROR: adjust_grid regeneration failed; keeping existing committed file:",
                    e,
                    file=sys.stderr,
                )
            else:
                print("ERROR: adjust_grid regeneration failed:", e, file=sys.stderr)
            sys.exit(1)

    indicators_path = os.path.join(OUT, "indicators.json")
    cheap_path = os.path.join(OUT, "cheap_vs_history.json")
    snapshot_path = os.path.join(OUT, "snapshot.json")
    stance_path = os.path.join(OUT, "rule_stance.json")
    if not os.path.isfile(indicators_path):
        print("WARN: indicators.json missing; skipping rule_stance.json", file=sys.stderr)
    else:
        from rule_stance_build import build_and_write

        try:
            build_and_write(cfg, OUT, indicators_path, snapshot_path)
            from buy_list_build import build_and_write as build_buy_list

            stance_file = os.path.join(OUT, "rule_stance.json")
            build_buy_list(cfg, OUT, indicators_path, snapshot_path, stance_file)
            from trim_list_build import build_and_write as build_trim_list

            build_trim_list(cfg, OUT, snapshot_path, stance_file)
        except FileNotFoundError as e:
            if os.environ.get("OP_SKIP_FETCH") == "1" and os.path.isfile(stance_path):
                print("WARN: rule stance inputs missing; keeping committed", stance_path, file=sys.stderr)
            else:
                print("ERROR:", e, file=sys.stderr)
                sys.exit(1)

        from cheap_vs_history_build import build_cheap_vs_history, write_output

        fetch_ok = os.environ.get("OP_SKIP_FETCH") != "1"
        try:
            cheap = build_cheap_vs_history(OUT, cfg, fetch_allowed=fetch_ok)
            from cape_stay_expensive import enrich_cheap_and_indicators

            enrich_cheap_and_indicators(OUT, cfg, cheap)
            write_output(OUT, cheap)
            from expensive_vs_history_build import build_expensive_vs_history, write_output as write_expensive

            write_expensive(OUT, build_expensive_vs_history(cheap, cfg, OUT))
        except FileNotFoundError as e:
            if os.environ.get("OP_SKIP_FETCH") == "1" and os.path.isfile(cheap_path):
                print("WARN: cheap_vs_history inputs missing; keeping committed", cheap_path, file=sys.stderr)
            else:
                print("ERROR:", e, file=sys.stderr)
                sys.exit(1)

    print("wrote", OUT, "as_of", as_of)


if __name__ == "__main__":
    main()