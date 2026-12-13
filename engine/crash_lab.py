#!/usr/bin/env python3
"""Single-instrument Crash Lab backtest: drop tranches, variant-B trend filter, VIX fear, dial drawdown boost."""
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

MARKER_KINDS_CHART = frozenset({"trigger", "tranche", "fear", "dial", "fear_signal", "sell"})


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
    if spec["type"] == "spy_us_only":
        spy = load_series(cdir, "yahoo_SPY.csv")
        return {d: spy[d] for d in dates if d in spy}, spec["label"]

    if spec["type"] == "acwi":
        px = load_series(cdir, f"yahoo_{spec['tickers'][0]['symbol']}.csv")
        return {d: px[d] for d in dates if d in px}, spec["label"]

    if spec["type"] == "spy_efa_blend":
        spy = load_series(cdir, "yahoo_SPY.csv")
        efa = load_series(cdir, "yahoo_EFA.csv")
        efa_keys = sorted(efa)
        efa_start = next((x for x in efa_keys if x >= spec["tickers"][1].get("available_from", "2001-08-15")), efa_keys[0])
        w_spy, w_efa = 0.6, 0.4
        out = {}
        blend_anchor = None
        ns = 1.0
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
    return vix, sorted(vix)


def cash_daily_rate(d, tbill):
    if d in tbill:
        annual = tbill[d] / 100.0
    else:
        keys = sorted(tbill)
        j = bisect.bisect_right(keys, d) - 1
        annual = tbill[keys[max(0, j)]] / 100.0
    return annual / 252.0


def dd_boost(bdd, boosts):
    for at, inc in sorted(boosts, reverse=True):
        if bdd >= at:
            return inc
    return 0.0


def hist(px, sorted_dates, d, n):
    j = bisect.bisect_right(sorted_dates, d)
    return [px[x] for x in sorted_dates[max(0, j - n) : j]]


def above_ma(px, sorted_dates, d, n):
    h = hist(px, sorted_dates, d, n)
    if len(h) < n:
        return True
    return h[-1] > sum(h) / len(h)


def episode_window(px, peak_date, end_cap, warmup_trading_days=280):
    sd = sorted(px)
    if peak_date not in px:
        raise ValueError(f"peak_date {peak_date} missing")
    peak_idx = bisect.bisect_left(sd, peak_date)
    warmup_start = sd[max(0, peak_idx - warmup_trading_days)]
    peak_px = px[peak_date]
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
    history_dates = [d for d in sd if warmup_start <= d <= end]
    trade_dates = [d for d in sd if peak_date <= d <= end]
    return history_dates, trade_dates, peak_px, end


def stand_in_drawdown_stats(px, trade_dates, peak_date):
    """Peak-to-trough on stand-in price vs max 52-week-high drawdown the rules use."""
    peak_px = px[peak_date]
    after = [d for d in trade_dates if d >= peak_date]
    min_px = min(px[d] for d in after)
    peak_to_trough = round(100 * (1 - min_px / peak_px), 2)
    max_rule = 0.0
    sd = sorted(px.keys())
    for d in after:
        h = hist(px, sd, d, 252)
        if len(h) >= 2:
            max_rule = max(max_rule, 1 - h[-1] / max(h))
    return dict(peak_to_trough_pct=peak_to_trough, max_rule_drawdown_pct=round(100 * max_rule, 2))


def recovery_calendar_days(curve, nav_key, peak_date):
    """Days from pre-crash peak to first day after the post-peak trough when NAV >= NAV at peak."""
    peak_val = next(c[nav_key] for c in curve if c["date"] == peak_date)
    after = [c for c in curve if c["date"] >= peak_date]
    if len(after) < 2:
        return None
    trough_i = max(range(len(after)), key=lambda i: -after[i][nav_key])
    if trough_i == 0:
        trough_i = max(range(1, len(after)), key=lambda i: -after[i][nav_key])
    trough_date = after[trough_i]["date"]
    for c in after[trough_i + 1 :]:
        if c[nav_key] >= peak_val - 0.01:
            return (dt.date.fromisoformat(c["date"]) - dt.date.fromisoformat(peak_date)).days
    return None


def simulate_static_8020(px, tbill, trade_dates, nav_start, eq_share, cost):
    """80/20 stand-in + cash, rebalanced on first trading day each calendar year."""
    eq_u, cash = 0.0, nav_start
    d0 = trade_dates[0]
    cash = nav_start * (1 - eq_share)
    eq_u = nav_start * eq_share * (1 - cost) / px[d0]
    curve_vals = []

    def nav(d):
        return eq_u * px[d] + cash

    for k, d in enumerate(trade_dates):
        cash *= 1 + cash_daily_rate(d, tbill)
        if k == 0 or trade_dates[k][:4] != trade_dates[k - 1][:4]:
            nv = nav(d)
            tgt_eq = eq_share * nv
            cur_eq = eq_u * px[d]
            if cur_eq > tgt_eq + 1:
                sell = (cur_eq - tgt_eq) / px[d]
                eq_u -= sell
                cash += sell * px[d] * (1 - cost)
            elif cur_eq < tgt_eq - 1:
                buy = min(cash, (tgt_eq - cur_eq))
                cash -= buy
                eq_u += buy * (1 - cost) / px[d]
        curve_vals.append(round(nav(d), 2))
    return curve_vals


def simulate(
    px,
    vix,
    vix_dates,
    tbill,
    sorted_px_dates,
    trade_dates,
    cfg,
    params,
    *,
    nav_start=1_000_000.0,
):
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
    initial_reserve = nav_start * (1 - eq_target)

    d0 = trade_dates[0]
    init_eq = nav_start * eq_target
    cash = initial_reserve
    eq_units = init_eq * (1 - cost) / px[d0]
    I_app = eq_target
    fired = set()
    tr_units = {}
    pend = []
    fear_fired = set()
    fear_units = 0.0
    trades = []
    markers = []

    bh_units = nav_start * (1 - cost) / px[d0]
    static_navs = simulate_static_8020(px, tbill, trade_dates, nav_start, eq_target, cost)

    def nav(d):
        return eq_units * px[d] + cash

    def dd_of(d):
        h = hist(px, sorted_px_dates, d, 252)
        if len(h) < 2:
            return 0.0
        return 1.0 - h[-1] / max(h)

    bv = vol_from_closes(hist(px, sorted_px_dates, d0, 253))
    trigger = clamp(db["base_drop"], db["trigger_floor"], db["trigger_cap"])

    first_of_month = lambda k: k == 0 or trade_dates[k][:7] != trade_dates[k - 1][:7]

    def vix_at(d):
        j = bisect.bisect_right(vix_dates, d) - 1
        return vix[vix_dates[j]] if j >= 0 else 20.0

    def vix_max(d0_, d1):
        j0, j1 = bisect.bisect_right(vix_dates, d0_), bisect.bisect_right(vix_dates, d1)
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
        markers.append(dict(date=d, kind="sell", level=rule, amount_sek=round(amt)))
        return amt

    curve = []

    def run_tranche_buy(lv, d, pre_nav, dd):
        share = tr_levels[lv][1]
        size = share * I_app * pre_nav
        if params.get("valuation_brake"):
            eq_frac = (eq_units * px[d]) / pre_nav if pre_nav > 0 else 0.0
            if eq_frac > I_app + 1e-9:
                size *= 0.5
        floor = max(0.05, (1 - I_app) - 0.15)
        if cash / pre_nav < floor and lv == 2:
            return
        if cash / pre_nav < floor:
            size *= 0.5
        if size <= 1:
            return
        bought = buy_equity(min(size, cash), d, f"T{lv + 1}")
        if bought > 0:
            tr_units[lv] = tr_units.get(lv, 0) + bought / px[d]
            markers.append(
                dict(date=d, kind="tranche", level=f"T{lv + 1}", dd_pct=round(100 * dd, 2), amount_sek=round(bought))
            )

    for k, d in enumerate(trade_dates):
        cash *= 1 + cash_daily_rate(d, tbill)
        pre_nav = nav(d)
        dd = dd_of(d)

        new_pend = []
        for kind, lv in pend:
            if kind == "T" and lv in fired:
                if tranche_allowed(lv, d):
                    run_tranche_buy(lv, d, pre_nav, dd)
                else:
                    new_pend.append((kind, lv))
            elif kind == "F" and lv in fear_fired:
                if params.get("trend_B", True) and not above_ma(px, sorted_px_dates, d, params.get("ma_days", 200)):
                    new_pend.append((kind, lv))
                    continue
                share = fear["levels"][lv][1]
                size = share * I_app * pre_nav
                if cash > 1:
                    bought = buy_equity(size, d, f"F{lv + 1}")
                    if bought > 0:
                        fear_units += bought / px[d]
                        markers.append(dict(date=d, kind="fear", level=f"F{lv + 1}", amount_sek=round(bought)))
            elif kind == "U":
                if tr_units:
                    q = sum(tr_units.values())
                    sell_equity(q * px[d], d, "tranche unwind (§8b)")
                    tr_units = {}
                fired.clear()
            elif kind == "FU":
                if fear_units > 0:
                    sell_equity(fear_units * px[d], d, "fear unwind (§4a)")
                    fear_units = 0.0
                fear_fired.clear()
        pend = new_pend

        if use_dial and (k == 0 or first_of_month(k)):
            bh = hist(px, sorted_px_dates, d, 252)
            bdd = 1 - bh[-1] / max(bh) if bh else 0
            Inew = clamp(dial_base + dd_boost(bdd, boosts), min_inv, max_inv)
            if Inew > I_app + 0.001:
                gap = (Inew - I_app) * pre_nav
                if gap > 1 and cash > 1:
                    deployed = buy_equity(min(gap, cash), d, "dial drawdown boost (§5.2)")
                    if deployed > 0:
                        markers.append(dict(date=d, kind="dial", amount_sek=round(deployed)))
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
            vmax = vix_max(trade_dates[k - 1], d) if k > 0 else v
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
                    run_tranche_buy(lv, d, pre_nav, dd)
                else:
                    pend.append((kind, lv))
            elif kind == "F":
                pend.append((kind, lv))
            elif kind == "U":
                if tr_units:
                    q = sum(tr_units.values())
                    sell_equity(q * px[d], d, "tranche unwind (§8b)")
                    tr_units = {}
                fired.clear()
            elif kind == "FU":
                if fear_units > 0:
                    sell_equity(fear_units * px[d], d, "fear unwind (§4a)")
                    fear_units = 0.0
                fear_fired.clear()

        n = nav(d)
        bh = bh_units * px[d]
        st = static_navs[k]
        curve.append(dict(date=d, nav=round(n, 2), bh_nav=round(bh, 2), static_8020_nav=round(st, 2), rule_dd_pct=round(100 * dd, 2)))

    peak_date = params["peak_date"]
    last = trade_dates[-1]
    end_nav, end_bh, end_st = nav(last), bh_units * px[last], static_navs[-1]

    def mdd_for(key):
        peak = nav_start
        mdd = 0.0
        for c in curve:
            peak = max(peak, c[key])
            mdd = min(mdd, c[key] / peak - 1)
        return round(mdd, 4)

    gross_buys = sum(t["amount"] for t in trades if t["side"] == "BUY")
    gross_sells = sum(t["amount"] for t in trades if t["side"] == "SELL")
    n_buys = sum(1 for t in trades if t["side"] == "BUY")
    n_sells = sum(1 for t in trades if t["side"] == "SELL")

    rec_rules = recovery_calendar_days(curve, "nav", peak_date)
    rec_bh = recovery_calendar_days(curve, "bh_nav", peak_date)
    rec_st = recovery_calendar_days(curve, "static_8020_nav", peak_date)

    dd_stats = stand_in_drawdown_stats(px, trade_dates, peak_date)

    def rec_label(days):
        return days if days is not None else "not recovered by window end"

    return dict(
        trigger=round(trigger, 4),
        curve=curve,
        markers=markers,
        trades=trades,
        drawdown_stats=dd_stats,
        metrics=dict(
            total_return=round(end_nav / nav_start - 1, 4),
            bh_total_return=round(end_bh / nav_start - 1, 4),
            static_8020_total_return=round(end_st / nav_start - 1, 4),
            max_drawdown=mdd_for("nav"),
            bh_max_drawdown=mdd_for("bh_nav"),
            static_8020_max_drawdown=mdd_for("static_8020_nav"),
            gross_buys_sek=round(gross_buys),
            gross_sells_sek=round(gross_sells),
            net_cash_into_equity_sek=round(gross_buys - gross_sells),
            starting_reserve_sek=round(initial_reserve),
            n_buys=n_buys,
            n_sells=n_sells,
            end_nav_sek=round(end_nav),
            end_bh_nav_sek=round(end_bh),
            end_static_8020_nav_sek=round(end_st),
            recovery_days_calendar_rules=rec_label(rec_rules),
            recovery_days_calendar_bh=rec_label(rec_bh),
            recovery_days_calendar_static_8020=rec_label(rec_st),
            **dd_stats,
        ),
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
    fear = dict(levels=[(l["vix_at_least"], l["size"]) for l in fz["levels"]], unwind_below=fz["unwind_below"])
    boosts = [(b["at_least"], b["boost"]) for b in cfg["dial"]["drawdown_boost"]]
    vb = cfg.get("valuation_brake") or {}
    valuation_brake = o.get("valuation_brake", vb.get("enabled", False))
    if isinstance(valuation_brake, str):
        valuation_brake = valuation_brake.lower() in ("1", "true", "yes")
    return dict(
        drop=db,
        valuation_brake=bool(valuation_brake),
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
    _hist, trade_dates, _peak_px, end = episode_window(px_all, crash["peak_date"], crash["sim_end_cap"])
    params = params_from_config(cfg, overrides)
    params["peak_date"] = crash["peak_date"]
    sim = simulate(px_all, vix, vix_dates, tbill, sd, trade_dates, cfg, params, nav_start=clab["defaults"]["nav_start"])
    vol_ex = clab["volatile_theme_example"]
    trig_ex = clamp(params["drop"]["base_drop"] * vol_ex["vol_ratio"], params["drop"]["trigger_floor"], params["drop"]["trigger_cap"])
    return dict(
        id=crash_id,
        title=crash["title"],
        stand_in_label=label,
        window=dict(
            warmup_start=_hist[0] if _hist else trade_dates[0],
            trade_start=crash["peak_date"],
            peak_date=crash["peak_date"],
            end=trade_dates[-1],
            end_reason="regain_pre_crash_high" if trade_dates[-1] < crash["sim_end_cap"] else "cap",
        ),
        trigger_pct=round(100 * sim["trigger"], 2),
        example_volatile_trigger_pct=round(100 * trig_ex, 2),
        volatile_example_note=vol_ex["label"],
        story_peak_note=crash.get("story_peak_note"),
        **sim,
    )


def downsample_curve(curve, markers, max_points=200):
    """Downsample NAV curve but keep every marker date on the series."""
    must = {m["date"] for m in markers if m.get("kind") in MARKER_KINDS_CHART}
    if len(curve) <= max_points and not must:
        return curve
    keep_idx = set(range(0, len(curve), max(1, len(curve) // max_points)))
    keep_idx.add(len(curve) - 1)
    date_to_i = {c["date"]: i for i, c in enumerate(curve)}
    for d in must:
        if d in date_to_i:
            keep_idx.add(date_to_i[d])
        else:
            j = min(range(len(curve)), key=lambda i: abs(i - bisect.bisect_left([c["date"] for c in curve], d)))
            keep_idx.add(j)
    return [curve[i] for i in sorted(keep_idx)]


def attach_plot_indices(curve, markers):
    """Snap each chart marker to nearest point on *curve* (for client draw)."""
    dates = [c["date"] for c in curve]
    out = []
    for m in markers:
        if m.get("kind") not in MARKER_KINDS_CHART:
            continue
        d = m["date"]
        if d in dates:
            idx = dates.index(d)
        else:
            idx = min(range(len(dates)), key=lambda i: abs(i - bisect.bisect_left(dates, d)))
        row = dict(m, plot_index=idx, plot_date=dates[idx])
        out.append(row)
    return out