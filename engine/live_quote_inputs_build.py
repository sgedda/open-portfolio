#!/usr/bin/env python3
"""Static inputs for the live-quote Pages Function (pinned triggers, units, ledger prices)."""
from __future__ import annotations

import json
import os


def _vol_path(cfg) -> str | None:
    pinned = os.path.join(cfg["_dir"], "data", "volatility.json")
    if os.path.isfile(pinned):
        return pinned
    return None


def build_live_quote_inputs(cfg, snapshot: dict) -> dict:
    vol_path = _vol_path(cfg)
    if not vol_path:
        raise FileNotFoundError("volatility.json missing — commit pinned volatility or run fetch-vol")
    vol = json.load(open(vol_path))
    vol_inst = vol.get("instruments") or {}

    uni = {u["id"]: u for u in cfg["universe"]}
    uni[cfg["reserve"]["id"]] = cfg["reserve"]

    positions = []
    for p in snapshot.get("positions") or []:
        if p.get("row_type") not in ("POSITION", "RESERVE"):
            continue
        iid = p["instrument_id"]
        v = vol_inst.get(iid) or {}
        ex = (uni.get(iid) or {}).get("exchange") or ""
        venue = "xlon" if "london" in ex.lower() else "xetra"
        permitted = venue != "xlon"
        row = dict(
            instrument_id=iid,
            isin=(p.get("isin") or "").strip(),
            units=float(p.get("units") or 0),
            currency=p.get("currency") or "EUR",
            venue=venue,
            permitted_live_delayed=permitted,
            ledger_price=float(p.get("price") or 0),
            ledger_price_date=(p.get("price_fetch_time") or snapshot.get("total", {}).get("snapshot_date") or "")[:10],
            ledger_price_source=p.get("price_source") or "ledger snapshot",
            pinned_high_52w=float(v.get("high_52w") or 0) or None,
            trigger_pct=float(v.get("trigger") or 0) * 100 if v.get("trigger") is not None else None,
            trigger_price_t1=float((v.get("trigger_prices") or {}).get("T1") or 0) or None,
            pinned_vol_as_of=vol.get("fetched_at"),
        )
        positions.append(row)

    bench = snapshot.get("benchmark") or {}
    total = snapshot.get("total") or {}
    bench_meta = vol_inst.get("BENCH") or {}

    return dict(
        version=1,
        base_currency=cfg["portfolio"]["base_currency"],
        snapshot_date=(total.get("snapshot_date") or "")[:10],
        official_nav_sek=float(total.get("value_base") or 0),
        official_benchmark_twr_pct=float(bench.get("twr_cumulative_pct") or 0),
        official_portfolio_twr_pct=float(total.get("twr_cumulative_pct") or 0),
        official_excess_return_pp=float(total.get("excess_return_pp") or 0),
        cumulative_contributions_sek=float(total.get("cumulative_contributions_base") or 1_000_000),
        benchmark=dict(
            instrument_id="BENCH",
            isin=(bench.get("isin") or cfg["benchmark"].get("isin") or "IE00B6R52259"),
            units=float(bench.get("units") or 0),
            currency=bench.get("currency") or "EUR",
            venue="xetra",
            ledger_price=float(bench.get("price") or 0),
            ledger_price_date=(bench.get("snapshot_date") or "")[:10],
            pinned_high_52w=float(bench_meta.get("high_52w") or 0) or None,
            trigger_pct=None,
            trigger_price_t1=None,
        ),
        positions=positions,
        vix_note=(
            "VIX is not shown live: Cboe index values require a separate display/redistribution "
            "licence for public websites. Use pinned indicators for VIX."
        ),
        excluded_live_sources_note=(
            "BTCW (London listing) has no delayed price we may republish on this site without an "
            "LSEG redistribution agreement; it is excluded from the live estimate. Ledger prices "
            "from third-party APIs (e.g. Yahoo) are never shown in the live block."
        ),
    )


def write_live_quote_inputs(cfg, site_out: str, snapshot_path: str) -> str:
    snapshot = json.load(open(snapshot_path))
    payload = build_live_quote_inputs(cfg, snapshot)
    out = os.path.join(site_out, "live_quote_inputs.json")
    json.dump(payload, open(out, "w"), indent=2)
    fn_data = os.path.join(cfg["_dir"], "..", "functions", "data")
    os.makedirs(fn_data, exist_ok=True)
    json.dump(payload, open(os.path.join(fn_data, "live_quote_inputs.json"), "w"), indent=2)
    return out