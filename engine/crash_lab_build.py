#!/usr/bin/env python3
"""Build pinned Crash Lab JSON for the static site."""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from config import load_portfolio
from crash_lab import (
    MARKER_KINDS_CHART,
    attach_plot_indices,
    downsample_curve,
    load_clab,
    params_from_config,
    run_crash,
)
from crash_lab_data import cache_dir, fetch_all


def pack_episode(r, max_curve=200):
    curve = downsample_curve(r["curve"], r["markers"], max_curve)
    plot_markers = attach_plot_indices(curve, r["markers"])
    chart_events = [m for m in r["markers"] if m.get("kind") in MARKER_KINDS_CHART]
    assert len(plot_markers) == len(chart_events), (len(plot_markers), len(chart_events), r["id"])
    return dict(
        id=r["id"],
        title=r["title"],
        stand_in_label=r["stand_in_label"],
        window=r["window"],
        trigger_pct=r["trigger_pct"],
        example_volatile_trigger_pct=r["example_volatile_trigger_pct"],
        volatile_example_note=r["volatile_example_note"],
        story_peak_note=r["story_peak_note"],
        metrics=r["metrics"],
        trades=r["trades"],
        markers=r["markers"],
        plot_markers=plot_markers,
        curve=curve,
    )


def _cfg_rules_variant(cfg: dict, version: str, *, valuation_brake: bool) -> dict:
    c = copy.deepcopy(cfg)
    c["portfolio"] = dict(c.get("portfolio") or {}, version=version)
    c["valuation_brake"] = {"enabled": valuation_brake}
    return c


def build_official(cfg, cdir, clab):
    cfg_v22 = _cfg_rules_variant(cfg, "2.2", valuation_brake=False)
    cfg_v23 = _cfg_rules_variant(cfg, "2.3", valuation_brake=True)
    crashes = {}
    for cid in clab["crashes"]:
        ep23 = pack_episode(run_crash(cfg_v23, cid, cdir))
        ep22 = run_crash(cfg_v22, cid, cdir)
        ep23["metrics_v22"] = ep22["metrics"]
        ep23["metrics_v23"] = ep23["metrics"]
        ep23["rules_comparison_note"] = (
            "v2.3 adds §4b valuation brake (half-size T1–T3 while equity share exceeds dial target); "
            "v2.2 runs the same window without that brake. Fear tranches unchanged."
        )
        crashes[cid] = ep23
    return dict(
        label="Hypothetical backtest on historical stand-ins — NOT the live Open Portfolio ledger. Past performance does not predict future results.",
        recovery_label="calendar days from pre-crash peak NAV to first close after the post-peak trough when NAV reaches the peak-NAV level again",
        rules_version=cfg["portfolio"].get("version", "2.3"),
        rules_versions_compared=["2.2", "2.3"],
        defaults=clab["defaults"],
        comparison_notes=dict(
            rules="v2.3 drop/fear/dial rules (§4b half-size drop tranches when above dial target); starts 80 % stand-in / 20 % cash on peak day",
            rules_v22="v2.2 — same mechanics without §4b valuation brake",
            bh="100 % buy-and-hold in the stand-in from the peak day (same starting capital)",
            static_8020="80 % stand-in / 20 % cash at the 3-month T-bill rate, rebalanced to 80/20 each calendar year (no dip-buying)",
        ),
        cash_flow_note=(
            "Gross buys can exceed the SEK 200,000 starting reserve because tranche and fear unwinds (rulebook §8b / §4a) "
            "sell back into cash; that cash can fund later buys. Gross buys/sells are not the same as net new money from the reserve."
        ),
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
                    curve = downsample_curve(r["curve"], r["markers"], 120)
                    pm = attach_plot_indices(curve, r["markers"])
                    grid["crashes"][cid][key] = dict(
                        params=ov,
                        metrics=r["metrics"],
                        trigger_pct=r["trigger_pct"],
                        curve=curve,
                        plot_markers=pm,
                        trades=r["trades"],
                    )
    return grid


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--portfolio", default="open-portfolio")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--grid", action="store_true")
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