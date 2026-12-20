#!/usr/bin/env python3
"""Today's drop/fear buy list for the fictional portfolio (educational; not advice).

Built from pinned volatility, ledger snapshot, indicators VIX, and portfolio config.
"""
from __future__ import annotations

import csv
import json
import os
from drop_due_dates import load_drop_cross_dates, portfolio_drop_due_since
from rule_stance_build import pinned_volatility_path
from valuation_brake_util import rules_evaluation_as_of, valuation_brake_active

DROP_TRANCHE_SIZES = (("T1", 1.0), ("T2", 1.5), ("T3", 2.0))
STATUS_ORDER = ("ready", "waiting", "approaching", "done")
STATUS_LABELS = {
    "ready": "Rule triggered",
    "waiting": "Waiting for trend filter",
    "approaching": "Approaching trigger",
    "done": "Already bought",
}


def _tranche_size_fracs(cfg: dict) -> dict[str, float]:
    out: dict[str, float] = {}
    for i, tr in enumerate(cfg.get("drop_buying", {}).get("tranches") or []):
        label = f"T{i + 1}"
        out[label] = float(tr["size"])
    return out


def _ledger_drop_trades(cfg) -> dict[tuple[str, str], dict]:
    """Map (instrument_id, engine_tranche e.g. T1) -> latest BUY trade row."""
    path = os.path.join(cfg["_dir"], "ledger", "trades.csv")
    if not os.path.isfile(path):
        return {}
    out: dict[tuple[str, str], dict] = {}
    for r in csv.DictReader(open(path)):
        if r.get("corrects_id") or r.get("side") != "BUY":
            continue
        rid = (r.get("rule_id") or "").strip()
        if rid.startswith("R-DROP-"):
            tr = rid.replace("R-DROP-", "")
            key = (r["instrument_id"], tr)
            out[key] = r
        elif rid.startswith("R-FEAR-"):
            tr = rid.replace("R-FEAR-", "").replace("F", "F")  # F1
            key = (r["instrument_id"], tr)
            out[key] = r
    return out


def _theme_weights(positions: dict[str, dict], meta: dict[str, dict]) -> dict[str, float]:
    tw: dict[str, float] = {}
    for pid, pos in positions.items():
        theme = (meta.get(pid) or {}).get("theme") or pos.get("theme") or ""
        if not theme or pid in ("XEON", "BENCH"):
            continue
        tw[theme] = tw.get(theme, 0.0) + float(pos.get("weight_pct") or 0)
    return tw


def _fear_tier(vix: float, cfg: dict) -> tuple[str | None, float]:
    fz = cfg.get("fear_tranche") or {}
    levels = list(fz.get("levels") or [])
    for i in range(len(levels) - 1, -1, -1):
        lvl = levels[i]
        if vix >= float(lvl["vix_at_least"]):
            return f"F{i + 1}", float(lvl["size"])
    return None, 0.0


def compute_buy_list(
    volatility: dict,
    snapshot: dict,
    indicators: dict,
    cfg: dict,
    rule_stance: dict | None = None,
) -> dict:
    vol_inst = volatility.get("instruments") or {}
    positions = {p["instrument_id"]: p for p in snapshot.get("positions", []) if p.get("instrument_id")}
    total = snapshot.get("total") or {}
    nav = float(total.get("value_base") or 0)
    inv = float(total.get("invested_share_pct") or 0)
    dial_tgt = float(total.get("dial_target_invested_pct") or 60.2)
    snapshot_date = (total.get("snapshot_date") or "")[:10]

    vix_box = next((i for i in indicators.get("indicators", []) if i.get("id") == "vix"), None)
    vix = float(vix_box["value"]) if vix_box else 0.0
    fear_exclude = set((cfg.get("fear_tranche") or {}).get("exclude_themes") or [])
    trend_b = ((cfg.get("trend_filter") or {}).get("variant") or "B") == "B"
    size_fracs = _tranche_size_fracs(cfg)
    theme_caps = {k: float(v) * 100 for k, v in (cfg.get("theme_caps") or {}).items()}
    meta = {u["id"]: u for u in cfg["universe"]}
    meta[cfg["reserve"]["id"]] = {**cfg["reserve"], "theme": "Reserve", "role": "reserve"}
    tw = _theme_weights(positions, meta)
    ledger = _ledger_drop_trades(cfg)
    cross_dates = load_drop_cross_dates(cfg)

    price_as_of = ""
    for row in vol_inst.values():
        if row.get("last_date"):
            price_as_of = max(price_as_of, row["last_date"])
    rules_as_of = rules_evaluation_as_of(snapshot, volatility)
    valuation_brake_on = valuation_brake_active(rules_as_of, inv, dial_tgt, cfg)

    rows: list[dict] = []

    def add_row(
        iid: str,
        tranche: str,
        status_key: str,
        dd: float,
        trigger_pct: float,
        size_frac: float,
        is_fear: bool,
    ):
        pos = positions.get(iid) or {}
        u = meta.get(iid, {})
        target_pct = float(pos.get("target_weight_pct") or 0)
        weight_pct = float(pos.get("weight_pct") or 0)
        cap_pct = float(pos.get("cap_pct") or 0)
        theme = u.get("theme") or pos.get("theme") or ""
        vol_row = vol_inst.get(iid) or {}
        name = vol_row.get("name") or u.get("name") or iid
        ticker = vol_row.get("symbol") or pos.get("ticker") or iid
        apply_brake = valuation_brake_on and not is_fear and status_key != "done"
        brake_mult = 0.5 if apply_brake else 1.0
        half_note = "half size: valuation brake (rule 4b)" if apply_brake else None
        planned_pct_of_target = round(size_frac * brake_mult * 100, 2)
        planned_pct_nav_raw = target_pct * size_frac * brake_mult

        pos_headroom = max(0.0, cap_pct - weight_pct) if cap_pct > 0 else None
        theme_cap = theme_caps.get(theme)
        theme_headroom = None
        if theme_cap is not None:
            theme_headroom = max(0.0, theme_cap - tw.get(theme, 0.0))

        planned_pct_nav_capped = planned_pct_nav_raw
        if pos_headroom is not None:
            planned_pct_nav_capped = min(planned_pct_nav_capped, pos_headroom)
        if theme_headroom is not None:
            planned_pct_nav_capped = min(planned_pct_nav_capped, theme_headroom)
        planned_sek = round(nav * planned_pct_nav_capped / 100.0, 0)

        due_since = None
        first_cross = None
        ledger_gap_note = None
        if status_key == "ready":
            due_since, first_cross = portfolio_drop_due_since(
                cfg,
                iid,
                tranche,
                vol_row,
                cross_dates,
                price_as_of=price_as_of,
                trend_variant_b=trend_b,
            )
            if (iid, tranche) not in ledger:
                if due_since and first_cross:
                    ledger_gap_note = (
                        f"Due since {due_since} for this portfolio (price first crossed trigger on {first_cross}), "
                        "not yet recorded in the ledger"
                    )
                elif due_since:
                    ledger_gap_note = f"Due since {due_since}, not yet recorded in the ledger"

        trade = ledger.get((iid, tranche))
        trade_info = None
        executed_sek = None
        executed_size_label = None
        if trade and status_key == "done":
            executed_sek = round(float(trade.get("gross_value_base") or 0), 0)
            executed_size_label = "full size (launch day 2026-12-09)"
            trade_info = {
                "trade_id": trade["trade_id"],
                "date": (trade.get("timestamp") or "")[:10],
                "href": f"/trades/#{trade['trade_id']}",
                "executed_sek": executed_sek,
                "size_label": executed_size_label,
            }
            planned_sek = executed_sek
            planned_pct_nav_capped = executed_sek / nav * 100.0 if nav > 0 else 0.0
            planned_pct_nav_raw = planned_pct_nav_capped
            half_note = None
            apply_brake = False

        rows.append(
            dict(
                instrument_id=iid,
                name=name,
                ticker=ticker,
                theme=theme,
                tranche=tranche,
                status_key=status_key,
                status_label=STATUS_LABELS[status_key],
                trade=trade_info,
                executed_sek=executed_sek,
                executed_size_label=executed_size_label,
                planned_pct_of_target=planned_pct_of_target,
                planned_pct_nav=round(planned_pct_nav_capped, 3),
                planned_pct_nav_unclamped=round(planned_pct_nav_raw, 3),
                planned_sek=planned_sek,
                half_size_applied=apply_brake,
                half_size_note=half_note,
                drawdown_pct=round(dd * 100, 1),
                trigger_pct=round(trigger_pct * 100, 1),
                position_cap_headroom_pp=round(pos_headroom, 2) if pos_headroom is not None else None,
                theme_cap_headroom_pp=round(theme_headroom, 2) if theme_headroom is not None else None,
                price_as_of=vol_row.get("last_date") or price_as_of,
                **({"due_since": due_since} if due_since else {}),
                ledger_gap_note=ledger_gap_note,
            )
        )

    for iid, row in vol_inst.items():
        if iid in ("XEON", "BENCH") or iid not in positions:
            continue
        if row.get("error") or "trigger" not in row:
            continue
        dd = max(0.0, -float(row["drawdown_from_52w_high"]))
        t = float(row["trigger"])
        levels = row.get("trigger_levels") or {}
        above_ma = float(row["last_close"]) > float(row.get("sma200") or 0)

        approaching = dd < t and (t - dd) <= 0.03
        crossed: list[str] = []
        for label, mult in DROP_TRANCHE_SIZES:
            lvl = float(levels.get(label, mult * t))
            if dd >= lvl:
                crossed.append(label)

        if not crossed and not approaching:
            continue

        if approaching and not crossed:
            add_row(iid, "T1", "approaching", dd, t, size_fracs.get("T1", 0.15), False)
            continue

        focal = crossed[-1]
        wait = focal != "T1" and trend_b and not above_ma
        ledger_hit = (iid, focal) in ledger
        if ledger_hit:
            st = "done"
        elif wait:
            st = "waiting"
        else:
            st = "ready"
        mult = next(m for lab, m in DROP_TRANCHE_SIZES if lab == focal)
        lvl = float(levels.get(focal, mult * t))
        add_row(iid, focal, st, dd, lvl, size_fracs.get(focal, 0.15), False)

    fear_tier, fear_size = _fear_tier(vix, cfg)
    if fear_tier:
        for u in cfg["universe"]:
            iid = u["id"]
            if u.get("theme") in fear_exclude or iid not in positions:
                continue
            row = vol_inst.get(iid) or {}
            if row.get("error"):
                continue
            above_ma = float(row.get("last_close") or 0) > float(row.get("sma200") or 0)
            if trend_b and not above_ma:
                st = "waiting"
            elif (iid, fear_tier) in ledger:
                st = "done"
            else:
                st = "ready"
            add_row(iid, fear_tier, st, max(0.0, -float(row.get("drawdown_from_52w_high", 0))), 0.0, fear_size, True)

    rows.sort(key=lambda r: (STATUS_ORDER.index(r["status_key"]), r["instrument_id"], r["tranche"]))

    xeon_id = cfg["reserve"]["id"]
    xeon_pos = positions.get(xeon_id) or {}
    reserve_sek = float(xeon_pos.get("value_base") or 0)
    reserve_pct = float(xeon_pos.get("weight_pct") or 0)
    deploy_ready = sum(r["planned_sek"] for r in rows if r["status_key"] == "ready")
    remaining = round(max(0.0, reserve_sek - deploy_ready), 0)

    ledger_gaps = [
        dict(
            instrument_id=r["instrument_id"],
            tranche=r["tranche"],
            name=r["name"],
            **({"due_since": r["due_since"]} if r.get("due_since") else {}),
            note=r.get("ledger_gap_note"),
        )
        for r in rows
        if r["status_key"] == "ready" and r.get("due_since")
    ]

    grouped = {k: [r for r in rows if r["status_key"] == k] for k in STATUS_ORDER}

    return dict(
        title="What the rules would buy today",
        as_of=total.get("snapshot_date") or price_as_of,
        price_as_of=price_as_of,
        nav_sek=round(nav, 2),
        valuation_brake_on=valuation_brake_on,
        rules_as_of=rules_as_of,
        vix=round(vix, 2),
        funding=dict(
            reserve_id=xeon_id,
            reserve_name=cfg["reserve"].get("name") or "Cash reserve (XEON)",
            reserve_pct=round(reserve_pct, 2),
            reserve_sek=round(reserve_sek, 0),
            planned_deploy_sek=round(deploy_ready, 0),
            remaining_reserve_sek=remaining,
        ),
        rows=rows,
        grouped=grouped,
        empty=len(rows) == 0,
        ledger_gaps=ledger_gaps,
    )


def build_and_write(cfg, site_out: str, indicators_path: str, snapshot_path: str, rule_stance_path: str | None = None):
    vol_path = pinned_volatility_path(cfg)
    if not os.path.isfile(vol_path):
        raise FileNotFoundError(vol_path)
    volatility = json.load(open(vol_path))
    snapshot = json.load(open(snapshot_path))
    indicators = json.load(open(indicators_path))
    rule_stance = None
    if rule_stance_path and os.path.isfile(rule_stance_path):
        rule_stance = json.load(open(rule_stance_path))
    out = compute_buy_list(volatility, snapshot, indicators, cfg, rule_stance)
    out_path = os.path.join(site_out, "buy_list_today.json")
    json.dump(out, open(out_path, "w"), indent=2)
    return out_path, out