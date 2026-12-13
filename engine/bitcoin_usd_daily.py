"""Pinned Bitcoin USD daily (FRED CBBTCUSD) for education stats — not sparklines."""
from __future__ import annotations

import json
import os
from typing import Any

FRED_SERIES_ID = "CBBTCUSD"
FRED_SOURCE_URL = f"https://fred.stlouisfed.org/series/{FRED_SERIES_ID}"
FRED_DOWNLOAD_URL = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={FRED_SERIES_ID}"
PINNED_FILENAME = "bitcoin_cbbtcusd_daily.json"


def pinned_path(cfg: dict) -> str:
    return os.path.join(cfg["_dir"], "data", PINNED_FILENAME)


def load_pinned(cfg: dict) -> dict[str, Any]:
    path = pinned_path(cfg)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    return json.load(open(path))


def daily_history(cfg: dict) -> list[dict[str, Any]]:
    return list(load_pinned(cfg).get("history") or [])


def peak_to_trough_2021_22(cfg: dict) -> dict[str, Any]:
    """Largest peak-to-trough in 2021–2022 on pinned daily closes (same series as indicators)."""
    pts = [(p["date"], float(p["value"])) for p in daily_history(cfg)]
    window = [(d, v) for d, v in pts if d >= "2021-01-01" and d <= "2022-12-31"]
    if len(window) < 2:
        raise ValueError("insufficient CBBTCUSD daily history for 2021–22")
    peak = max(window, key=lambda x: x[1])
    after = [(d, v) for d, v in window if d >= peak[0]]
    trough = min(after, key=lambda x: x[1])
    dd = round(100.0 * (trough[1] / peak[1] - 1.0), 1)
    prov = load_pinned(cfg).get("provenance") or {}
    return {
        "series_id": FRED_SERIES_ID,
        "source_url": prov.get("source_url") or FRED_SOURCE_URL,
        "download_url": prov.get("download_url") or FRED_DOWNLOAD_URL,
        "fetched_at": prov.get("fetched_at"),
        "window": "2021-01-01–2022-12-31 (daily close)",
        "peak_date": peak[0],
        "peak_usd": round(peak[1], 2),
        "trough_date": trough[0],
        "trough_usd": round(trough[1], 2),
        "peak_to_trough_pct": dd,
    }