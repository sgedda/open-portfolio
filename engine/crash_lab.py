#!/usr/bin/env python3
"""Single-instrument Crash Lab backtest: drop tranches, variant-B trend filter, VIX fear, optional dial drawdown boost."""
import bisect
import copy
import csv
import datetime as dt
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from config import load_portfolio

import yaml


def load_clab(cfg):
    return yaml.safe_load(open(os.path.join(cfg["_dir"], "crash_lab.config.yaml")))


def load_series(cdir, name):
    p = os.path.join(cdir, name)
    return {r[0]: float(r[1]) for r in list(csv.reader(open(p)))[1:]}


def vol_from_closes(closes):
    r = [math.log(closes[j] / closes[j - 1]) for j in range(1, len(closes))]
    return statistics.stdev(r) * math.sqrt(252) if len(r) > 20 else 0.15


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def build_stand_in(cdir, spec, dates):
    """Return dict date->price for dates in *dates* (sorted)."""
    if spec["type"] == "spy_us_only":
        spy = load_series(cdir, "yahoo_SPY.csv")
        return {d: spy[d] for d in dates if d in spy}, spec["label"]

    if spec["type"] == "acwi":
        px = load_series(cdir, f"yahoo_{spec['tickers'][0]['symbol']}.csv")
        return {d: px[d] for d in dates if d in px}, spec["label"]

    if spec["type"] == "spy_efa_blend":
        spy = load_series(cdir, "yahoo_SPY.csv")
        efa = load_series(cdir, "yahoo_EFA.csv")
        efa_from = spec["tickers"][1].get("available_from", "2001-08-15")
        efa_keys = sorted(efa)
        efa_start = next((x for x in efa_keys if x >= efa_from), efa_keys[0])
        w_spy, w_efa = 0.6, 0.4
        out = {}
        blend_anchor = None
        ns, ne = 1.0, 1.0
        for d in dates:
            if d not in spy:
                continue
            if d < efa_start:
                if not out:
                    ns = 100.0 / spy[d]
                out[d] = spy[d] * ns
            else:
                if blend_anchor is None:
                    blend_anchor = d
                    ns = 100.0 / spy[d]
                    ne = 100.0 / efa[d]
                out[d] = w_spy * spy[d] * ns + w_efa * efa[d] * ne
        return out, spec["label"]

    raise ValueError(spec["type"])


def align_vix(cdir):
    vix = load_series(cdir, "fred_VIXCLS.csv")
    dates = sorted(vix)
    return vix, dates


def cash_daily_rate(d, tbill):
    """Approximate daily cash return from annualised 3-month T-bill %."""
    if d in tbill:
        annual = tbill[d] / 100.0
    else:
        keys = sorted(tbill)
        j = bisect.bisect_right(keys, d) - 1
        annual = tbill[keys[max(0, j)]] / 100.0
    return annual / 252.0


def dd_boost(bdd, boosts):
    b = 0.0
    for at, inc in sorted(boosts, reverse=True):
        if bdd >= at:
            b = inc
            break
    return b


def hist(px, sorted_dates, d, n):
    j = bisect.bisect_right(sorted_dates, d)
    sl = sorted_dates[max(0, j - n) : j]
    return [px[x] for x in sl]


def above_ma(px, sorted_dates, d, n):
    h = hist(px, sorted_dates, d, n)
    if len(h) < n:
        return True
    return h[-1] > sum(h) / len(h)


def pick_window(px, sim_start, peak_date, end_cap):
    sd = sorted(d for d in px if d >= sim_start)
    if peak_date not in px:
        raise ValueError(f"peak_date {peak_date} missing from stand-in")
    peak_px = px[peak_date]
    peak_idx = bisect.bisect_left(sd, peak_date)
    start = sd[max(0, peak_idx - 280)]
    trough_seen = False
    end = None
    for d in sd:
        if d <= peak_date:
            continue
        if px[d] <= peak_px * 0.85:
            trough_seen = True
        if trough_seen and px[d] >= peak_px:
            end = d
            break
    if end is None:
        end = end_cap if end_cap <= sd[-1] else sd[-1]
    dates = [d for d in sd if start <= d <= end]
    return dates, peak_px, peak_date, end


def simulate(
    px,
    vix,
    vix_dates,
    tbill,
    sorted_px_dates,
    dates,
    cfg,
    params,
    *,
    nav_start=1_000_000.0,
):
    """params: base_drop, trigger_floor, trigger_cap, tranches, rearm_at, ma_days, trend_B, fear levels, dial boosts."""
    db = params["drop"]
    tr_levels = [(t["level"], t["size"]) for t in db["tranches"]]
    rearm = db["rearm_at"]
    cost = params.get("cost", 0.001)
    eq_target = params["equity_target"]
    dial_base = params.get("dial_base", eq_target)
    min_inv, max_inv = params["dial_min"], params["dial_max"]
    boosts = params.get("dd_boosts", [])
    use_dial = params.get("include_dial_boost", True)
    fear = params.get("fear")

    eq_units = 0.0
    cash = nav_start
    # initialise at first close
    d0 = dates[0]
    init_eq = nav_start * eq_target
    cash = nav_start - init_eq
    eq_units = init_eq * (1 - cost) / px[d0]

    I_app = eq_target
    fired = set()
    tr_units = {}
    pend = []
    fear_fired = set()
    fear_units = 0.0
    fear_wait = set()
    trades = []
    markers = []

    def nav(d):
        return eq_units * px[d] + cash

    def dd_of(d):
        h = hist(px, sorted_px_dates, d, 252)
        if len(h) < 2:
            return 0.0
        return 1.0 - h[-1] / max(h)

    def refresh_trigger(d):
        bv = vol_from_closes(hist(px, sorted_px_dates, d, 253))
        iv = bv
        return clamp(db["base_drop"] * iv / bv, db["trigger_floor"], db["trigger_cap"])

    trigger = refresh_trigger(d0)
    markers.append(dict(date=d0, kind="start", label="Backtest start", dd=0.0, trigger_pct=round(100 * trigger, 2)))

    first_of_month = lambda k: k == 0 or dates[k][:7] != dates[k - 1][:7]

    def vix_at(d):
        j = bisect.bisect_right(vix_dates, d) - 1
        if j < 0:
            return 20.0
        return vix[vix_dates[j]]

    def vix_max(d0_, d1):
        j0 = bisect.bisect_right(vix_dates, d0_)
        j1 = bisect.bisect_right(vix_dates, d1)
        vals = [vix[x] for x in vix_dates[j0:j1]]
        return max(vals) if vals else vix_at(d1)

    def tranche_allowed(lv, d):
        if not params.get("trend_B", True):
            return True
        return lv == 0 or above_ma(px, sorted_px_dates, d, params.get("ma_days", 200))

    def buy_equity(amt, d, rule):
        nonlocal cash, eq_units
        if amt <= 1 or cash < 1:
            return 0.0
        amt = min(amt, cash)
        cash -= amt
        eq_units += amt * (1 - cost) / px[d]
        trades.append(dict(date=d, side="BUY", amount=round(amt), rule=rule))
        return amt

    def sell_equity(amt, d, rule):
        nonlocal cash, eq_units
        val = eq_units * px[d]
        amt = min(amt, val)
        if amt <= 1:
            return 0.0
        eq_units -= amt / px[d]
        cash += amt * (1 - cost)
        trades.append(dict(date=d, side="SELL", amount=round(amt), rule=rule))
        return amt

    curve = []
    bh_units = nav_start * (1 - cost) / px[d0]
    peak_nav = nav_start
    recover_date = None

    for k, d in enumerate(dates):
        # cash interest
        cash *= 1.0 + cash_daily_rate(d, tbill)

        pre_nav = nav(d)
        dd = dd_of(d)

        # execute pending from prior close
        new_pend = []
        for kind, lv in pend:
            if kind == "T" and lv in fired:
                if tranche_allowed(lv, d):
                    share = tr_levels[lv][1]
                    size = share * I_app * pre_nav
                    p, floor = pre_nav and (cash / pre_nav), max(0.05, (1 - I_app) - 0.15)
                    if cash / pre_nav < floor and lv == 2:
                        pass
                    elif cash / pre_nav < floor:
                        size *= 0.5
                    if size > 1 and cash >= 1:
                        bought = buy_equity(size, d, f"T{lv + 1}")
                        if bought > 0:
                            tr_units[lv] = tr_units.get(lv, 0) + bought / px[d]
                            markers.append(
                                dict(
                                    date=d,
                                    kind="tranche",
                                    level=f"T{lv + 1}",
                                    dd_pct=round(100 * dd, 2),
                                    trigger_pct=round(100 * trigger, 2),
                                    amount_sek=round(bought),
                                )
                            )
                else:
                    new_pend.append((kind, lv))
            elif kind == "F" and lv in fear_fired:
                if params.get("trend_B", True) and not above_ma(px, sorted_px_dates, d, params.get("ma_days", 200)):
                    fear_wait.add(lv)
                else:
                    share = fear["levels"][lv][1]
                    size = share * I_app * pre_nav
                    if cash > 1:
                        bought = buy_equity(size, d, f"F{lv + 1}")
                        if bought > 0:
                            fear_units += bought / px[d]
                            markers.append(
                                dict(date=d, kind="fear", level=f"F{lv + 1}", vix=round(vix_at(d), 1), amount_sek=round(bought))
                            )
            elif kind == "U":
                if tr_units:
                    q = sum(tr_units.values())
                    if q > 0:
                        sell_equity(q * px[d], d, "tranche unwind")
                    tr_units = {}
                fired.clear()
            elif kind == "FU":
                if fear_units > 0:
                    sell_equity(fear_units * px[d], d, "fear unwind")
                    fear_units = 0.0
                fear_fired.clear()
                fear_wait.clear()
        pend = new_pend

        # monthly dial boost check
        if use_dial and (k == 0 or first_of_month(k)):
            bh = hist(px, sorted_px_dates, d, 252)
            bdd = 1.0 - bh[-1] / max(bh) if bh else 0
            Inew = clamp(dial_base + dd_boost(bdd, boosts), min_inv, max_inv)
            if Inew > I_app + 0.001:
                gap = (Inew - I_app) * pre_nav
                if gap > 1 and cash > 1:
                    deployed = buy_equity(min(gap, cash), d, "dial drawdown boost")
                    if deployed > 0:
                        markers.append(dict(date=d, kind="dial", boost_pp=round(100 * (Inew - dial_base), 1), amount_sek=round(deployed)))
                I_app = Inew

        sig = []
        if dd <= rearm * trigger and (tr_units or fired):
            sig.append(("U", None))
        for lv, (mult, _) in enumerate(tr_levels):
            if lv not in fired and dd >= mult * trigger:
                sig.append(("T", lv))
                fired.add(lv)
                markers.append(
                    dict(
                        date=d,
                        kind="trigger",
                        level=f"T{lv + 1} signal",
                        dd_pct=round(100 * dd, 2),
                        threshold_pct=round(100 * mult * trigger, 2),
                    )
                )

        if fear:
            v = vix_at(d)
            vmax = vix_max(dates[k - 1], d) if k > 0 else v
            if v < fear["unwind_below"] and (fear_fired or fear_units > 0):
                sig.append(("FU", None))
            else:
                for lv, (th, _) in enumerate(fear["levels"]):
                    if lv not in fear_fired and vmax >= th:
                        sig.append(("F", lv))
                        fear_fired.add(lv)
                        markers.append(dict(date=d, kind="fear_signal", level=f"F{lv + 1}", vix_max=round(vmax, 1)))

        for kind, lv in sig:
            if kind == "T":
                if tranche_allowed(lv, d):
                    share = tr_levels[lv][1]
                    size = share * I_app * pre_nav
                    p = cash / pre_nav if pre_nav else 0
                    floor = max(0.05, (1 - I_app) - 0.15)
                    if p < floor and lv == 2:
                        continue
                    if p < floor:
                        size *= 0.5
                    if size > 1:
                        bought = buy_equity(min(size, cash), d, f"T{lv + 1}")
                        if bought > 0:
                            tr_units[lv] = tr_units.get(lv, 0) + bought / px[d]
                            markers.append(
                                dict(
                                    date=d,
                                    kind="tranche",
                                    level=f"T{lv + 1}",
                                    dd_pct=round(100 * dd, 2),
                                    amount_sek=round(bought),
                                )
                            )
                else:
                    pend.append((kind, lv))
            elif kind == "F":
                pend.append((kind, lv))
            elif kind == "U":
                if tr_units:
                    q = sum(tr_units.values())
                    sell_equity(q * px[d], d, "tranche unwind")
                    tr_units = {}
                fired.clear()
            elif kind == "FU":
                if fear_units > 0:
                    sell_equity(fear_units * px[d], d, "fear unwind")
                    fear_units = 0.0
                fear_fired.clear()

        n = nav(d)
        bh = bh_units * px[d]
        curve.append(dict(date=d, nav=round(n, 2), bh_nav=round(bh, 2), dd_pct=round(100 * dd, 2), equity_pct=round(100 * eq_units * px[d] / n, 2)))
        if n > peak_nav:
            peak_nav = n

    last = dates[-1]
    end_nav = nav(last)
    end_bh = bh_units * px[last]
    peak_a, peak_b = nav_start, nav_start
    mdd_p = mdd_b = 0.0
    for c in curve:
        peak_a = max(peak_a, c["nav"])
        peak_b = max(peak_b, c["bh_nav"])
        mdd_p = min(mdd_p, c["nav"] / peak_a - 1)
        mdd_b = min(mdd_b, c["bh_nav"] / peak_b - 1)

    peak_i = next(i for i, c in enumerate(curve) if c["date"] == params.get("peak_date"))
    nav_at_peak = curve[peak_i]["nav"]
    for c in curve[peak_i:]:
        if c["nav"] >= nav_at_peak:
            recover_date = c["date"]
            break

    cash_deployed = sum(t["amount"] for t in trades if t["side"] == "BUY")

    return dict(
        trigger=round(trigger, 4),
        curve=curve,
        markers=markers,
        metrics=dict(
            total_return=round(end_nav / nav_start - 1, 4),
            bh_total_return=round(end_bh / nav_start - 1, 4),
            max_drawdown=round(mdd_p, 4),
            bh_max_drawdown=round(mdd_b, 4),
            cash_deployed_sek=round(cash_deployed),
            n_buys=sum(1 for t in trades if t["side"] == "BUY"),
            n_trades=len(trades),
            end_nav_sek=round(end_nav),
            end_bh_nav_sek=round(end_bh),
            days_to_recover_nav=((dt.date.fromisoformat(recover_date) - dt.date.fromisoformat(params["peak_date"])).days if recover_date else None),
        ),
        trades=trades,
    )


def params_from_config(cfg, overrides=None):
    o = overrides or {}
    db = copy.deepcopy(cfg["drop_buying"])
    if "base_drop" in o:
        db["base_drop"] = float(o["base_drop"])
    if "trigger_floor" in o:
        db["trigger_floor"] = float(o["trigger_floor"])
    tranches = copy.deepcopy(db["tranches"])
    if "tranche_t1_size" in o:
        tranches[0]["size"] = float(o["tranche_t1_size"])
    db["tranches"] = tranches
    clab = load_clab(cfg)
    defaults = clab["defaults"]
    tf = cfg.get("trend_filter") or {}
    trend_on = o.get("trend_filter", tf.get("enabled", True))
    if isinstance(trend_on, str):
        trend_on = trend_on.lower() in ("1", "true", "yes")
    fz = cfg["fear_tranche"]
    fear = dict(
        levels=[(l["vix_at_least"], l["size"]) for l in fz["levels"]],
        unwind_below=fz["unwind_below"],
    )
    boosts = [(b["at_least"], b["boost"]) for b in cfg["dial"]["drawdown_boost"]]
    return dict(
        drop=db,
        equity_target=float(o.get("equity_target", defaults["equity_target"])),
        dial_base=float(o.get("dial_base", defaults["dial_base"])),
        include_dial_boost=defaults.get("include_dial_drawdown_boost", True),
        dial_min=cfg["dial"]["min_invested"],
        dial_max=cfg["dial"]["max_invested"],
        dd_boosts=boosts,
        fear=fear if fz.get("enabled") else None,
        trend_B=trend_on and tf.get("variant", "B") == "B",
        ma_days=int(tf.get("ma_days", 200)),
        cost=defaults.get("cost_per_trade", 0.001),
    )


def run_crash(cfg, crash_id, cdir, overrides=None):
    clab = load_clab(cfg)
    crash = clab["crashes"][crash_id]
    spy_dates = sorted(load_series(cdir, "yahoo_SPY.csv"))
    px_all, label = build_stand_in(cdir, crash["stand_in"], spy_dates)
    vix, vix_dates = align_vix(cdir)
    tbill = load_series(cdir, "fred_DTB3.csv")
    sd = sorted(px_all)
    dates, peak_px, peak_date, end = pick_window(px_all, crash["sim_start"], crash["peak_date"], crash["sim_end_cap"])
    params = params_from_config(cfg, overrides)
    params["peak_date"] = peak_date
    sim = simulate(px_all, vix, vix_dates, tbill, sd, dates, cfg, params, nav_start=clab["defaults"]["nav_start"])
    vol_ex = clab["volatile_theme_example"]
    trig_ex = clamp(params["drop"]["base_drop"] * vol_ex["vol_ratio"], params["drop"]["trigger_floor"], params["drop"]["trigger_cap"])
    peak_dd = max(c["dd_pct"] for c in sim["curve"])
    return dict(
        id=crash_id,
        title=crash["title"],
        stand_in_label=label,
        window=dict(start=dates[0], peak_date=peak_date, end=dates[-1], end_reason="regain_pre_crash_high" if dates[-1] < crash["sim_end_cap"] else "cap"),
        peak_drawdown_pct=peak_dd,
        trigger_pct=round(100 * sim["trigger"], 2),
        example_volatile_trigger_pct=round(100 * trig_ex, 2),
        volatile_example_note=vol_ex["label"],
        story_peak_note=crash.get("story_peak_note"),
        **sim,
    )