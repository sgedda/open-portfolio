#!/usr/bin/env python3
"""Runs the unified engine: day-one allocation (design v2, and v1 for reference) and the 12-month HINDSIGHT (a) v1, (b) v2, (c) benchmark.
Outputs data/hindsight_v2.json, data/dayone_v2.json, data/trades_*.csv"""
import json, os, sys, csv, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engine as E
D = os.environ.get("OP_DATA_DIR", os.path.expanduser("~/.cache/open-portfolio/open-portfolio"))
ids = sorted({x["id"] for dsg in (E.V1, E.V2, E.V3) for x in dsg["inst"]} | {o["id"] for o in E.V2["overflow"]} | {"BENCH", "XEON"})
env = E.Env(ids)
last = max(env.P["BENCH"])
start = str(dt.date.fromisoformat(last) - dt.timedelta(days=365))
out = {"note": "HINDSIGHT on real past prices, NOT a track record. Rules applied with today's knowledge of the instrument list (look-ahead in the choice of instruments and, for v2, in the non-US valuation percentiles held constant at the 2026-11-30 reading).", "runs": {}}
# v2.2 (2026-12-10): trend filter variant B is official (T1 always buys; T2/T3 and fear tranches need price > 200-day average); engine default reads config trend_filter.
# v2.1 rules (Sebastian, 2026-12-10): no trend filter (removed from the engine); monthly contributions are parked in XEON and deployed only by buy
# signals (drop tranche, dial rising, VIX fear tranche, rebalancing). Variant "v21_alt" additionally lets the basket rebalance use parked reserve above its target.
RUNS = [("a_v1", E.V1, dict(trend="A")), ("b_v2", E.V2, dict(park_contributions=True, rebal_full=True, trend="A")), ("c_v3", E.V3, dict(park_contributions=True, rebal_full=True)),
        ("c_v3_alt_rebal_only_winners", E.V3, dict(park_contributions=True, rebal_full=False)), ("c_v3_oldrule_monthly_deploy", E.V3, dict(park_contributions=False, rebal_full=False)),
        # reference only: the same v2+ design under the previous rule v2.1 (no trend filter, variant A)
        ("c_v3_reference_v21_no_trend_filter", E.V3, dict(park_contributions=True, rebal_full=True, trend="A"))]
for key, dsg, kw in RUNS:
    r, tr, dates = E.run(dsg, env, start, last, **kw)
    out["runs"][key] = r
    with open(os.path.join(D, f"trades_hindsight_{key}.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date", "side", "id", "sek", "rule"]); w.writerows(tr)
json.dump(out, open(os.path.join(D, "hindsight_v2.json"), "w"), indent=1, default=str)
# day one (last common close = 2026-12-08), launch capital only
day = {}
for key, dsg in (("v1", E.V1), ("v2", E.V2), ("v3", E.V3)):
    r, tr, dates = E.run(dsg, env, last, last)
    day[key] = dict(result=r, trades=tr)
json.dump(day, open(os.path.join(D, "dayone_v2.json"), "w"), indent=1, default=str)
for k, r in out["runs"].items():
    print(k, r["window"], "TWR %.2f%% XIRR %.2f%% | bench TWR %.2f%% XIRR %.2f%% | end %s bench %s contributed %s | MDD %.1f%% / bench %.1f%% | risk share end %.1f%% trades %d" % (
        100*r["twr"], 100*r["xirr"], 100*r["bench_twr"], 100*r["bench_xirr"], r["end_value_sek"], r["bench_end_value_sek"], r["total_contributed_sek"],
        100*r["max_drawdown_portfolio"], 100*r["max_drawdown_benchmark"], 100*r["risk_asset_share_end"], r["n_trades"]))
