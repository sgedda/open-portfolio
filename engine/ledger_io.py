"""Write append-only ledger rows from an engine run (day-one launch)."""
import csv
import datetime as dt
import json
import os
from zoneinfo import ZoneInfo

import engine as E
from ledger_rules import rule_map, thesis_link, _meta

TZ = ZoneInfo("Europe/Stockholm")


def note_for(rule_id, iid, cfg):
    if rule_id.startswith("R-DROP"):
        return f"Launch day: drop tranche {rule_id[-2:]} for {iid} (already crossed on the launch close, rulebook §4)."
    if rule_id == "R-OVERFLOW":
        return "Launch day: overflow sleeve filled from reserve above the 20 % XEON target (rulebook §6)."
    if rule_id == "R-LAUNCH" and iid == cfg["reserve"]["id"]:
        return "Launch capital parked in the EUR overnight reserve (XEON) before deployment (rulebook §6a)."
    if rule_id == "R-LAUNCH":
        return "Launch day: initial deployment to dial-scaled targets (rulebook §11)."
    return "Launch day trade."


def _ts_close(day: str) -> str:
    return f"{day}T17:35:00+01:00"


def _price_meta(cfg, env, iid, day):
    sym = E.vj[iid]["symbol"]
    vol = json.load(open(os.path.join(cfg["_data"], "volatility.json")))
    fetched = vol.get("fetched_at", dt.datetime.now(TZ).isoformat(timespec="seconds"))
    inst = vol.get("instruments", {}).get(iid if iid != "BENCH" else "BENCH", {})
    price = env.P[iid][day]
    ccy = env.ccy[iid]
    fx = env.fx(ccy, day) if ccy != cfg["portfolio"]["base_currency"] else 1.0
    fx_sym = "EURSEK=X" if ccy == "EUR" else ("USDSEK=X" if ccy == "USD" else "")
    fx_src = f"Yahoo {fx_sym} close" if fx_sym else ""
    src = f"Yahoo Finance chart API {sym}"
    return price, ccy, fx, fx_src, src, fetched


def expand_trades(cfg, env, day, engine_trades, launch_capital, skips):
    """Turn engine (day, side, id, sek_amt, rule) rows into ledger rows, with XEON funding."""
    cost_r = cfg["costs"]["per_trade_risk_instruments"]
    xeon = cfg["reserve"]["id"]
    rows = []
    seq = [0]

    def add_row(iid, side, qty, gross_base, cost_base, rule_id, eng_rule=None, dd="", trig=""):
        if iid in skips:
            return
        m = _meta(cfg)[iid]
        price, ccy, fx, fx_src, src, fetched = _price_meta(cfg, env, iid, day)
        seq[0] += 1
        rows.append(
            dict(
                trade_id=f"T-{day.replace('-', '')}-{seq[0]:03d}",
                timestamp=_ts_close(day),
                signal_timestamp=_ts_close(day),
                instrument_id=iid,
                isin=m.get("isin", ""),
                ticker=m.get("ticker", m.get("id", iid)),
                exchange=m.get("exchange", ""),
                side=side,
                quantity=round(qty, 8),
                price=round(price, 6),
                currency=ccy,
                fx_rate_to_base=round(fx, 6),
                fx_source=fx_src,
                fx_fetch_time=fetched,
                gross_value_base=round(gross_base, 2),
                cost_base=round(cost_base, 2),
                price_source=src,
                price_fetch_time=fetched,
                rule_id=rule_id,
                thesis_link=thesis_link(cfg, iid),
                drawdown_at_signal=dd,
                trigger_used=trig,
                note=note_for(rule_id, iid, cfg),
                corrects_id="",
            )
        )

    add_row(xeon, "BUY", launch_capital / env.sek(xeon, day), launch_capital, 0.0, "R-LAUNCH")

    for _d, side, iid, amt, eng_rule in engine_trades:
        if side != "BUY" or iid == xeon:
            continue
        rule_id = rule_map(eng_rule)
        net = amt * (1 - cost_r if iid != xeon else 0)
        qty = net / env.sek(iid, day)
        add_row(xeon, "SELL", amt / env.sek(xeon, day), amt, 0.0, rule_id)
        add_row(iid, "BUY", qty, amt, amt - net, rule_id, eng_rule)

    return rows


def write_cash_flows(cfg, day):
    path = os.path.join(cfg["_dir"], "ledger", "cash_flows.csv")
    cap = float(cfg["portfolio"]["launch_capital"])
    rows = [
        ("CF-" + day.replace("-", "") + "-P", day, _ts_close(day), "PORTFOLIO", "initial_capital", cap, "SEK", cap, "", "", "R-LAUNCH", "", "Launch capital SEK 1,000,000 (fictional).", ""),
        ("CF-" + day.replace("-", "") + "-B", day, _ts_close(day), "BENCHMARK", "initial_capital", cap, "SEK", cap, "", "", "R-LAUNCH", "", "Launch capital (benchmark, identical flow).", ""),
    ]
    hdr = next(csv.reader(open(path)))
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=hdr)
        for r in rows:
            w.writerow(dict(zip(hdr, r)))


def write_trades(cfg, trade_rows):
    path = os.path.join(cfg["_dir"], "ledger", "trades.csv")
    hdr = next(csv.reader(open(path)))
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=hdr)
        for r in trade_rows:
            w.writerow({h: r.get(h, "") for h in hdr})


def write_inception_snapshot(cfg, env, day, result, bench_units):
    path = os.path.join(cfg["_dir"], "ledger", "snapshots.csv")
    hdr = next(csv.reader(open(path)))
    now = dt.datetime.now(TZ).isoformat(timespec="seconds")
    sid = f"S-{day.replace('-', '')}"
    cap = float(cfg["portfolio"]["launch_capital"])
    from liveday import positions

    units = positions(cfg)
    vals = {i: q * env.sek(i, day) for i, q in units.items() if q}
    nav = sum(vals.values())
    bench_val = bench_units * env.sek("BENCH", day)

    def row(base):
        return {h: base.get(h, "") for h in hdr}

    rows = []
    targets = result.get("targets_last") or {}
    for iid, q in sorted(units.items()):
        if abs(q) < 1e-12:
            continue
        price, ccy, fx, fx_src, src, fetched = _price_meta(cfg, env, iid, day)
        v = vals[iid]
        meta = _meta(cfg).get(iid, {})
        rows.append(
            row(
                dict(
                    snapshot_id=sid,
                    snapshot_date=day,
                    generated_at=now,
                    weekly="false",
                    row_type="RESERVE" if iid == cfg["reserve"]["id"] else "POSITION",
                    instrument_id=iid,
                    isin=meta.get("isin", ""),
                    units=round(q, 6),
                    price=round(price, 6),
                    currency=ccy,
                    fx_rate_to_base=round(fx, 6),
                    fx_source=fx_src,
                    fx_fetch_time=fetched,
                    value_base=round(v, 2),
                    weight_pct=round(100 * v / nav, 2),
                    target_weight_pct=round(100 * targets.get(iid, 0), 2) if targets else "",
                    cap_pct=round(100 * meta.get("cap", 0), 2) if meta.get("cap") else "",
                    drawdown_from_52w_high="",
                    price_source=src,
                    price_fetch_time=fetched,
                    stale_prices="false",
                )
            )
        )

    twr_p = nav / cap - 1
    twr_b = bench_val / cap - 1
    inv_share = 100 * (1 - vals.get(cfg["reserve"]["id"], 0) / nav)
    rows.append(
        row(
            dict(
                snapshot_id=sid,
                snapshot_date=day,
                generated_at=now,
                weekly="false",
                row_type="TOTAL",
                instrument_id="",
                value_base=round(nav, 2),
                weight_pct="100",
                cumulative_return_pct=round(100 * twr_p, 4),
                benchmark_value_base=round(bench_val, 2),
                excess_return_pp=round(100 * (twr_p - twr_b), 4),
                external_cash_flow_base=cap,
                cumulative_contributions_base=cap,
                subperiod_return=round(twr_p, 6),
                twr_cumulative_pct=round(100 * twr_p, 4),
                xirr_pct="",
                invested_share_pct=round(inv_share, 2),
                dial_target_invested_pct=round(100 * result.get("I_applied", 0), 2),
            )
        )
    )
    rows.append(
        row(
            dict(
                snapshot_id=sid,
                snapshot_date=day,
                generated_at=now,
                weekly="false",
                row_type="BENCHMARK",
                instrument_id="ACWI",
                isin=cfg["benchmark"]["isin"],
                units=round(bench_units, 6),
                price=round(env.P["BENCH"][day], 6),
                currency=cfg["benchmark"]["currency"],
                value_base=round(bench_val, 2),
                weight_pct="100",
                cumulative_return_pct=round(100 * twr_b, 4),
                external_cash_flow_base=cap,
                cumulative_contributions_base=cap,
                subperiod_return=round(twr_b, 6),
                twr_cumulative_pct=round(100 * twr_b, 4),
            )
        )
    )

    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=hdr)
        for r in rows:
            w.writerow(r)


def instruments_with_errors(cfg):
    vol = json.load(open(os.path.join(cfg["_data"], "volatility.json")))
    return [iid for iid, r in vol.get("instruments", {}).items() if r.get("error")]


def run_dayone_write(cfg):
    """Fetch-dependent day-one: run engine for last benchmark date and append ledger rows."""
    skips = set()
    for iid in instruments_with_errors(cfg):
        if iid not in ("BENCH", "XEON"):
            skips.add(iid)

    ids = [u["id"] for u in cfg["universe"] if u["id"] not in skips] + ["BENCH", "XEON"]
    env = E.Env(ids)
    last = max(env.P["BENCH"])
    launch = float(cfg["portfolio"]["launch_capital"])
    result, trades, _ = E.run(E.V3, env, last, last, launch=launch, park_contributions=True, rebal_full=True)
    cost = cfg["costs"]["per_trade_risk_instruments"]
    bench_units = launch * (1 - cost) / env.sek("BENCH", last)

    trade_rows = expand_trades(cfg, env, last, trades, launch, skips)
    write_cash_flows(cfg, last)
    write_trades(cfg, trade_rows)
    write_inception_snapshot(cfg, env, last, result, bench_units)

    skipped = sorted(skips)
    summary = dict(
        snapshot_date=last,
        nav_sek=round(sum(r["gross_value_base"] for r in trade_rows if r["side"] == "BUY" and r["instrument_id"] != cfg["reserve"]["id"]), 2),
        result=result,
        skipped_instruments=skipped,
        n_trades=len(trade_rows),
    )
    json.dump(summary, open(os.path.join(cfg["_data"], "dayone_ledger_summary.json"), "w"), indent=2, default=str)
    return summary