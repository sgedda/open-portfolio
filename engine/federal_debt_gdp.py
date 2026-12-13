"""Pinned US federal debt ÷ GDP (FRED GFDEGDQ188S) for education charts."""
from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any

FRED_SERIES_ID = "GFDEGDQ188S"
FRED_SOURCE_URL = f"https://fred.stlouisfed.org/series/{FRED_SERIES_ID}"
FRED_DOWNLOAD_URL = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={FRED_SERIES_ID}"
PINNED_FILENAME = "federal_debt_gdp_quarterly.json"

DEBT_CHART_CAPTION = (
    "Federal debt as a share of GDP has tended to rise across cycles. Governments often face "
    "incentives to keep nominal rates below inflation over long horizons (**financial repression**), "
    "which can erode savers’ purchasing power even when headline CPI looks contained."
)
DEBT_CHART_CAVEAT = (
    "The long-run trend can be directionally right while a **single tightening cycle** still delivers "
    "**large drawdowns** in hedge assets — often on the order of **50–80 %** (Bitcoin’s 2022 daily peak-to-trough "
    "was about **77 %** on pinned FRED data). That is why these sleeves stay **capped** and are bought in "
    "**tranches**, not all at once."
)
DEBT_CHART_TIMING = "This gap is a **long-term** argument about incentives and purchasing power — **not a timing signal**."


def pinned_path(cfg: dict) -> str:
    return os.path.join(cfg["_dir"], "data", PINNED_FILENAME)


def load_pinned(cfg: dict) -> dict[str, Any]:
    path = pinned_path(cfg)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    return json.load(open(path))


def quarterly_history(cfg: dict) -> list[dict[str, Any]]:
    raw = load_pinned(cfg)
    return list(raw.get("history") or [])


def _fetched_plain(iso: str | None) -> str | None:
    if not iso:
        return None
    try:
        s = iso.replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        return dt.strftime("%-d %b %Y") if os.name != "nt" else dt.strftime("%d %b %Y").lstrip("0")
    except ValueError:
        return None


def build_debt_gdp_chart(cfg: dict) -> dict[str, Any]:
    pinned = load_pinned(cfg)
    prov = pinned.get("provenance") or {}
    hist = quarterly_history(cfg)
    if not hist:
        raise ValueError("federal debt GDP history empty")
    latest = hist[-1]
    val = float(latest["value"])
    return {
        "series_id": FRED_SERIES_ID,
        "source_url": prov.get("source_url") or FRED_SOURCE_URL,
        "download_url": prov.get("download_url") or FRED_DOWNLOAD_URL,
        "fetched_at": prov.get("fetched_at"),
        "fetched_at_plain": _fetched_plain(prov.get("fetched_at")),
        "license_note": prov.get(
            "license_note",
            "FRED GFDEGDQ188S: Federal Debt: Total Public Debt as Percent of Gross Domestic Product "
            "(U.S. Treasury / BEA via FRED). FRED lists this as U.S. government data; see Notes on the FRED series page.",
        ),
        "unit": "% of GDP",
        "latest": {
            "date": latest["date"],
            "value": val,
            "value_display": f"{round(val, 1)}%",
        },
        "points": [{"date": p["date"], "value": float(p["value"])} for p in hist],
        "caption": DEBT_CHART_CAPTION,
        "caveat": DEBT_CHART_CAVEAT,
        "timing_note": DEBT_CHART_TIMING,
    }