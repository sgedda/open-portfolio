#!/usr/bin/env python3
"""First calendar date each drop tranche line was satisfied (pinned daily closes)."""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
from typing import Any


def _read_prices(cfg, symbol: str) -> list[tuple[dt.date, float]]:
    for base in (cfg.get("_data"), os.path.join(cfg["_dir"], "data")):
        if not base:
            continue
        path = os.path.join(base, f"prices_{symbol}.csv")
        if not os.path.isfile(path):
            continue
        rows: list[tuple[dt.date, float]] = []
        for r in csv.DictReader(open(path)):
            d = dt.date.fromisoformat(r["date"])
            col = next(k for k in r.keys() if k.startswith("close"))
            rows.append((d, float(r[col])))
        rows.sort(key=lambda x: x[0])
        return rows
    return []


def first_tranche_cross_dates(
    cfg,
    instrument_id: str,
    vol_row: dict,
    *,
    trend_variant_b: bool = True,
) -> dict[str, str | None]:
    """Return YYYY-MM-DD first date each tranche (T1–T3) met trigger + trend rules."""
    sym = vol_row.get("symbol")
    if not sym:
        return {}
    prices = _read_prices(cfg, sym)
    if len(prices) < 253:
        return {}
    levels = vol_row.get("trigger_levels") or {}
    t = float(vol_row["trigger"])
    out: dict[str, str | None] = {"T1": None, "T2": None, "T3": None}
    for label, mult in (("T1", 1.0), ("T2", 1.5), ("T3", 2.0)):
        lvl = float(levels.get(label, mult * t))
        for i in range(252, len(prices)):
            window = prices[i - 251 : i + 1]
            d, c = prices[i]
            high = max(p for _, p in window)
            dd = 1.0 - c / high if high > 0 else 0.0
            if dd < lvl:
                continue
            if label != "T1" and trend_variant_b:
                closes = [p for _, p in window[-200:]]
                if len(closes) < 200 or c <= sum(closes) / len(closes):
                    continue
            out[label] = d.isoformat()
            break
    return out


def write_pinned_cross_dates(cfg) -> str | None:
    """Optional: write portfolios/.../data/drop_first_cross_dates.json from live price CSVs."""
    vol_path = os.path.join(cfg["_dir"], "data", "volatility.json")
    if not os.path.isfile(vol_path):
        return None
    vol = json.load(open(vol_path))
    trend_b = ((cfg.get("trend_filter") or {}).get("variant") or "B") == "B"
    inst: dict[str, Any] = {}
    for iid, row in (vol.get("instruments") or {}).items():
        if iid in ("BENCH", "XEON") or row.get("error"):
            continue
        inst[iid] = first_tranche_cross_dates(cfg, iid, row, trend_variant_b=trend_b)
    out_path = os.path.join(cfg["_dir"], "data", "drop_first_cross_dates.json")
    json.dump(
        dict(volatility_as_of=vol.get("fetched_at"), instruments=inst),
        open(out_path, "w"),
        indent=2,
    )
    return out_path


def load_drop_cross_dates(cfg) -> dict[str, dict[str, str | None]]:
    path = os.path.join(cfg["_dir"], "data", "drop_first_cross_dates.json")
    if not os.path.isfile(path):
        return {}
    payload = json.load(open(path))
    return dict(payload.get("instruments") or {})


def portfolio_drop_due_since(
    cfg,
    instrument_id: str,
    tranche: str,
    vol_row: dict,
    cross_dates: dict[str, dict[str, str | None]],
    *,
    price_as_of: str,
    trend_variant_b: bool = True,
) -> tuple[str, str | None]:
    """First close on or after launch when tranche trigger was met (ledger R-DROP not required)."""
    from valuation_brake_util import portfolio_launch_date

    launch = portfolio_launch_date(cfg)
    launch_d = dt.date.fromisoformat(launch)
    pinned_first = (cross_dates.get(instrument_id) or {}).get(tranche)
    first_cross_note = pinned_first if pinned_first and pinned_first < launch else None

    levels = vol_row.get("trigger_levels") or {}
    t = float(vol_row["trigger"])
    mult = {"T1": 1.0, "T2": 1.5, "T3": 2.0}.get(tranche, 1.0)
    lvl = float(levels.get(tranche, mult * t))
    vol_last = (vol_row.get("last_date") or price_as_of or launch)[:10]
    dd_now = max(0.0, -float(vol_row.get("drawdown_from_52w_high", 0)))

    sym = vol_row.get("symbol")
    if not sym:
        if dd_now >= lvl and vol_last >= launch:
            return vol_last, first_cross_note
        return (price_as_of or launch), first_cross_note
    prices = _read_prices(cfg, sym)
    if len(prices) < 253:
        if dd_now >= lvl and vol_last >= launch:
            return vol_last, first_cross_note
        return (price_as_of or launch), first_cross_note

    for i in range(252, len(prices)):
        d, c = prices[i]
        if d < launch_d:
            continue
        window = prices[i - 251 : i + 1]
        high = max(p for _, p in window)
        dd = 1.0 - c / high if high > 0 else 0.0
        if dd < lvl:
            continue
        if tranche != "T1" and trend_variant_b:
            closes = [p for _, p in window[-200:]]
            if len(closes) < 200 or c <= sum(closes) / len(closes):
                continue
        due = d.isoformat()
        if vol_last and due < vol_last and dd_now >= lvl and vol_last >= launch:
            due = vol_last
        return due, first_cross_note

    if dd_now >= lvl and vol_last >= launch:
        return vol_last, first_cross_note
    return (price_as_of or launch), first_cross_note