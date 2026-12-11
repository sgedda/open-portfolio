#!/usr/bin/env python3
"""Build pinned Crash Lab JSON for the static site."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from config import load_portfolio
from crash_lab import load_clab, params_from_config, run_crash
from crash_lab_data import cache_dir, fetch_all


def downsample(curve, max_points=180):
    if len(curve) <= max_points:
        return curve
    step = max(1, len(curve) // max_points)
    out = curve[::step]
    if out[-1] != curve[-1]:
        out.append(curve[-1])
    return out


def build_official(cfg, cdir, clab):
    params = params_from_config(cfg)
    crashes = {}
    for cid in clab["crashes"]:
        r = run_crash(cfg, cid, cdir)
        crashes[cid] = dict(
            id=r["id"],
            title=r["title"],
            stand_in_label=r["stand_in_label"],
            window=r["window"],
            peak_drawdown_pct=r["peak_drawdown_pct"],
            trigger_pct=r["trigger_pct"],
            example_volatile_trigger_pct=r["example_volatile_trigger_pct"],
            volatile_example_note=r["volatile_example_note"],
            story_peak_note=r["story_peak_note"],
            metrics=r["metrics"],
            markers=r["markers"],
            curve=downsample(r["curve"]),
        )
    return dict(
        label="Hypothetical backtest on historical stand-ins — NOT the live Open Portfolio ledger. Past performance does not predict future results.",
        rules_version=cfg["portfolio"].get("version", "2.2"),
        defaults=clab["defaults"],
        params_official=params_from_config(cfg),
        crashes=crashes,
    )


def build_grid(cfg, cdir, clab):
    grid = dict(label="Crash Lab calculator grid (hypothetical)", crashes={})
    gspec = clab["grid"]
    for cid in clab["crashes"]:
        grid["crashes"][cid] = {}
        for bd in gspec["base_drop"]:
            for trend in gspec["trend_filter"]:
                for t1 in gspec["tranche_t1_size"]:
                    key = f"bd={bd}|trend={int(trend)}|t1={t1}"
                    ov = dict(base_drop=bd, trend_filter=trend, tranche_t1_size=t1)
                    r = run_crash(cfg, cid, cdir, ov)
                    grid["crashes"][cid][key] = dict(
                        params=ov,
                        metrics=r["metrics"],
                        trigger_pct=r["trigger_pct"],
                        curve=downsample(r["curve"], 120),
                        markers=r["markers"],
                    )
    return grid


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--portfolio", default="open-portfolio")
    ap.add_argument("--fetch", action="store_true", help="download Yahoo/FRED series into gitignored cache")
    ap.add_argument("--grid", action="store_true", help="also build crash_lab_grid.json (slow)")
    a = ap.parse_args()
    cfg = load_portfolio(a.portfolio)
    clab = load_clab(cfg)
    cdir = cache_dir(cfg)
    out_dir = os.path.join(HERE, "..", "site", "public", "data")
    has_cache = os.path.exists(os.path.join(cdir, "yahoo_SPY.csv"))
    if a.fetch:
        fetch_all(cfg, clab, force=True)
        has_cache = True
    elif not has_cache and os.environ.get("OP_SKIP_FETCH") == "1":
        if os.path.exists(os.path.join(out_dir, "crash_lab.json")):
            print("OP_SKIP_FETCH=1 and no cache; keeping committed crash_lab.json")
            return
        raise SystemExit("Committed crash_lab.json missing")
    elif not has_cache:
        fetch_all(cfg, clab, force=False)
    os.makedirs(out_dir, exist_ok=True)
    official = build_official(cfg, cdir, clab)
    json.dump(official, open(os.path.join(out_dir, "crash_lab.json"), "w"), indent=1)
    if a.grid or os.environ.get("OP_REGENERATE_CRASH_GRID") == "1":
        json.dump(build_grid(cfg, cdir, clab), open(os.path.join(out_dir, "crash_lab_grid.json"), "w"), indent=0)
    print("wrote crash_lab.json", len(official["crashes"]), "crashes")


if __name__ == "__main__":
    main()