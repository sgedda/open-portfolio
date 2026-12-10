#!/usr/bin/env python3
"""What-if adjustments for the site "Adjust" panel (docs/site-spec.md).

Applies a visitor's slider values (bounded by the `adjustable` section of portfolio.config.yaml) to an in-memory COPY of the config
and re-runs the 12-month HINDSIGHT and the launch-day allocation.  Never writes to the config file or the ledger.

  python engine/cli.py adjust --set btc_weight=4 --set min_invested=0.6
Output: <data cache>/adjust_whatif.json  (official vs adjusted: TWR, XIRR, max drawdown, end value, day-one allocation)
"""
import copy, datetime as dt, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

def bounds(cfg):
    return {p["id"]: p for p in cfg.get("adjustable", {}).get("params", [])}

def validate(cfg, values):
    b = bounds(cfg); out = {}
    for k, v in values.items():
        if k not in b: raise SystemExit(f"unknown adjustable parameter '{k}'. Allowed: {', '.join(b)}")
        v = float(v); p = b[k]
        if not (p["min"] <= v <= p["max"]): raise SystemExit(f"{k}={v} outside bounds [{p['min']}, {p['max']}]")
        out[k] = v
    return out

def apply(cfg, values):
    c = copy.deepcopy(cfg); uni = {u["id"]: u for u in c["universe"]}
    strat = [u for u in c["universe"] if u["role"] != "overflow"]
    def shift(group_ids, delta):
        """change the total weight of group_ids by delta (pp of mix); the difference is spread over the other strategy rows pro rata."""
        cur = sum(uni[i]["weight"] for i in group_ids); others = [u for u in strat if u["id"] not in group_ids]
        tot_o = sum(u["weight"] for u in others)
        for i in group_ids: uni[i]["weight"] = uni[i]["weight"] * (cur + delta) / cur if cur else 0
        for u in others: u["weight"] = u["weight"] * (tot_o - delta) / tot_o
    if "btc_weight" in values: shift(["BTCW"], values["btc_weight"] - uni["BTCW"]["weight"])
    if "ai_theme_shift" in values:
        ai = [u["id"] for u in strat if u["theme"] == "AI"]; shift(ai, values["ai_theme_shift"])
    if "min_invested" in values: c["dial"]["min_invested"] = values["min_invested"]
    if "monthly_contribution" in values: c["contributions"]["monthly_amount"] = values["monthly_contribution"]
    if "trigger_base_drop" in values: c["drop_buying"]["base_drop"] = values["trigger_base_drop"]
    return c

def summary(r):
    return dict(window=r["window"], twr=r["twr"], xirr=r["xirr"], max_drawdown=r["max_drawdown_portfolio"], end_value_sek=r["end_value_sek"],
                bench_twr=r["bench_twr"], bench_xirr=r["bench_xirr"], bench_max_drawdown=r["max_drawdown_benchmark"], bench_end_value_sek=r["bench_end_value_sek"])

def _resolve_end_date(env, as_of_date):
    """Pin hindsight window end to a ledger snapshot date (reproducible builds)."""
    if not as_of_date:
        return max(env.P["BENCH"])
    dates = sorted(env.P["BENCH"])
    if as_of_date in env.P["BENCH"]:
        return as_of_date
    import bisect

    j = bisect.bisect_right(dates, as_of_date) - 1
    if j < 0:
        raise SystemExit(f"as-of date {as_of_date} before available price history")
    return dates[j]


def whatif(cfg, values, as_of_date=None):
    os.environ["OP_PORTFOLIO"] = cfg["_dir"]; os.environ["OP_DATA_DIR"] = cfg["_data"]
    import engine as E
    vals = validate(cfg, values)
    ids = sorted({x["id"] for x in E.V3["inst"]} | {o["id"] for o in E.V3["overflow"]} | {"BENCH", "XEON"})
    env = E.Env(ids)
    last = _resolve_end_date(env, as_of_date)
    start = str(dt.date.fromisoformat(last) - dt.timedelta(days=365))
    kw = dict(park_contributions=True, rebal_full=True)          # v2.1 rules
    off, _, _ = E.run(E.V3, env, start, last, contrib=cfg["contributions"]["monthly_amount"], **kw)
    off_day, _, _ = E.run(E.V3, env, last, last, **kw)
    saved = dict(CFG=E.CFG, DB=E.DB, MIN=E.fc.MIN_INV)
    try:
        c = apply(cfg, vals); E.CFG = c; E.DB = c["drop_buying"]; E.fc.MIN_INV = c["dial"]["min_invested"]
        d = E.design_from_config(c, "adjusted what-if")
        adj, _, _ = E.run(d, env, start, last, contrib=c["contributions"]["monthly_amount"], **kw)
        adj_day, _, _ = E.run(d, env, last, last, **kw)
        weights = {u["id"]: round(u["weight"], 2) for u in c["universe"] if u["role"] != "overflow"}
    finally:
        E.CFG, E.DB, E.fc.MIN_INV = saved["CFG"], saved["DB"], saved["MIN"]
    out = dict(
               as_of_date=last,
               label="WHAT-IF / HINDSIGHT on real past prices - NOT a track record; does not change the official portfolio or ledger.",
               adjustments=vals, bounds=bounds(cfg),
               official=dict(hindsight=summary(off), dayone_weights=off_day.get("final_weights")),
               adjusted=dict(hindsight=summary(adj), dayone_weights=adj_day.get("final_weights"), strategy_weights=weights))
    return out
