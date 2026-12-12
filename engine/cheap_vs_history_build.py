#!/usr/bin/env python3
"""Build cheap-vs-history payload for the Markets home page (descriptive only)."""
from __future__ import annotations

import json
import os
import statistics
from typing import Any

import yaml

from cheap_episodes import compute_cheap_episodes
from cheap_indicator_history import (
    chart_points_from_history,
    episode_points_for_indicator,
    pinned_gold_silver_path,
)
from indicator_math import percentile_in_history, state_band

HERE = os.path.dirname(os.path.abspath(__file__))


def _rulebook_explainer(cfg: dict) -> dict:
    import rulebook_anchors

    rb = os.path.join(cfg["_dir"], "rulebook.md")
    drop = rulebook_anchors.href_for_subsection(rb, "drop-buying")
    reserve = rulebook_anchors.href_for_subsection(rb, "reserve")
    return {
        "title": "Description, not a forecast",
        "body": (
            "Cheap vs its own past tells you where today sits in history — it does **not** predict when prices will rise. "
            "Cheap markets can get cheaper and stay cheap for years."
        ),
        "quote": "Markets can stay irrational longer than you can stay solvent",
        "quote_attribution": "often attributed to John Maynard Keynes (attribution uncertain)",
        "rules_wait": (
            "Open Portfolio’s fictional rules are built to **wait**: no leverage, staged "
            f"[drop tranches]({drop}) on deeper falls, and a "
            f"[cash reserve]({reserve}) until signals fire — not a bet on immediate mean reversion."
        ),
    }


DISCLAIMER = (
    "Cheap vs this item’s own history is descriptive context only — not a recommendation to buy or sell. "
    "Some markets stay cheap for years when structural problems persist (value-trap risk)."
)

INDICATOR_ITEMS = [
    ("us-shiller-cape", "cape", "US Shiller CAPE"),
    ("us-trailing-pe", "sp500_trailing_pe", "US trailing P/E (S&P 500)"),
    ("us-buffett", "buffett_indicator", "Buffett indicator (US)"),
    ("copper-gold", "copper_gold_ratio", "Copper ÷ gold ratio"),
    ("gold-nominal", "gold", "Gold (COMEX futures, USD)"),
    ("brent-oil", "brent_oil", "Brent crude oil"),
    ("wti-oil", "wti_oil", "WTI crude oil"),
]

NOT_COVERED = [
    {
        "name": "Regional CAPE (US large/small, Europe, Japan, EM, China, India, …)",
        "reason": "Not covered: data licence does not allow republishing (Research Affiliates / Portfolio Lab tables and Siblis cross-check rows were removed from this repo).",
    },
    {
        "name": "Frontier markets (aggregate)",
        "reason": "No reliable free published CAPE or P/E history for a frontier aggregate in our pinned sources.",
    },
    {
        "name": "Global sector P/E (e.g. tech, utilities)",
        "reason": "No free, citable long history series in the indicator pipeline; MSCI sector forward P/E is proprietary.",
    },
]

PORTFOLIO_MAP = {
    "us-shiller-cape": {
        "holdings": ["CSPX", "CNDX"],
        "thesis": None,
        "note": "Feeds the fictional portfolio valuation dial (§5).",
    },
    "us-trailing-pe": {
        "holdings": ["CSPX", "CNDX", "EUNK", "EIMI"],
        "thesis": None,
        "note": "Relates to our US / global equity core sleeves.",
    },
    "us-buffett": {
        "holdings": ["CSPX", "CNDX", "EUNK", "EIMI"],
        "thesis": None,
        "note": "Relates to our US / global equity core (market cap vs GDP proxy).",
    },
    "copper-gold": {"holdings": ["COPX", "SGLD"], "thesis": "energy-transition-materials"},
    "gold-nominal": {"holdings": ["SGLD"], "thesis": "gold"},
    "gold-silver": {"holdings": ["SGLD"], "thesis": "gold"},
    "brent-oil": {
        "holdings": [],
        "thesis": "energy-transition-materials",
        "note": "Energy theme; no direct Brent futures holding.",
    },
    "wti-oil": {"holdings": [], "thesis": None},
}


def _cheap_band(pct: float | None, *, lower_is_cheaper: bool = True) -> str:
    if pct is None:
        return "unknown"
    st = state_band(pct)
    if not lower_is_cheaper:
        st = {"low": "high", "typical": "typical", "high": "low"}[st]
    return {"low": "cheap", "typical": "fair", "high": "expensive"}[st]


def _band_label(band: str) -> str:
    return {
        "cheap": "Cheap vs own history",
        "fair": "Fair vs own history",
        "expensive": "Expensive vs own history",
        "unknown": "Band unknown",
    }[band]


def _median_history(points: list[dict]) -> float | None:
    vals = [float(p["value"]) for p in points if p.get("value") is not None]
    if not vals:
        return None
    return round(statistics.median(vals), 4)


def _history_window_label(hist: list[dict]) -> str:
    if not hist:
        return "full available history"
    first = hist[0]["date"][:7] if len(hist[0]["date"]) >= 7 else hist[0]["date"]
    return f"full history since {first[:4]} ({len(hist)} monthly points)"


def _attach_episodes(item: dict, episode_points: list[dict]) -> None:
    item["cheap_episodes"] = compute_cheap_episodes(episode_points)
    ep = item["cheap_episodes"]
    if ep.get("available") and ep.get("episode_count", 0) > 0:
        item["cheap_episodes_compact"] = (
            f"Cheap lasted up to {ep['longest_duration_months']} mo (median {ep['median_duration_months']} mo, "
            f"{ep['episode_count']} episodes)"
        )
    elif ep.get("available") is False:
        item["cheap_episodes_compact"] = None
    else:
        item["cheap_episodes_compact"] = "No past cheap-band episodes in history"


def _item_from_indicator(
    box: dict,
    slug: str,
    title: str,
    full_hist: list[dict],
) -> dict | None:
    if not full_hist:
        return None
    value = box.get("value")
    if value is None:
        value = full_hist[-1]["value"]
    pct, since = percentile_in_history([(p["date"], p["value"]) for p in full_hist], float(value))
    band = _cheap_band(float(pct) if pct is not None else None)
    spark = chart_points_from_history(full_hist)
    return {
        "id": slug,
        "name": title,
        "kind": "indicator",
        "metric": box.get("name"),
        "value": value,
        "value_display": box.get("value_display"),
        "unit": box.get("unit", ""),
        "as_of": box.get("as_of"),
        "percentile": round(float(pct), 1) if pct is not None else None,
        "history_window": _history_window_label(full_hist),
        "band": band,
        "band_label": _band_label(band),
        "source_provider": box.get("source_provider"),
        "source_name": box.get("source_name"),
        "source_url": box.get("source_url"),
        "series_id": box.get("series_id"),
        "indicator_id": box.get("id"),
        "indicator_href": box.get("read_more_href") or f"/indicators/{box['id']}/",
        "history_chart": {
            "points": spark,
            "median": _median_history(full_hist),
            "window": "full",
        },
        "lower_is_cheaper": True,
    }


def _load_gold_silver(cfg: dict, fetch_allowed: bool) -> tuple[list[dict], dict]:
    pin = pinned_gold_silver_path(cfg)
    if os.path.isfile(pin):
        j = json.load(open(pin))
        return j.get("history") or [], j.get("provenance") or {}
    if not fetch_allowed:
        return [], {}
    try:
        from indicators import fetch_yahoo_daily_chunked, sorted_series

        gold_d, _, _ = fetch_yahoo_daily_chunked("GC=F", start_year=2000)
        silver_d, ps, _ = fetch_yahoo_daily_chunked("SI=F", start_year=2000)
        gm = {d[:7]: float(v) for d, v in sorted_series(gold_d)}
        by_m = {}
        for d, sv in sorted_series(silver_d):
            ym = d[:7]
            g = gm.get(ym)
            if g and sv:
                by_m[ym] = round(float(g) / float(sv), 4)
        hist = [{"date": ym, "value": v} for ym, v in sorted(by_m.items())]
        import datetime as dt
        from zoneinfo import ZoneInfo

        prov = {
            "source_url": ps or "https://finance.yahoo.com/",
            "series_id": "SI=F / GC=F",
            "fetched_at": dt.datetime.now(ZoneInfo("Europe/Stockholm")).isoformat(timespec="seconds"),
        }
        json.dump({"history": hist, "provenance": prov}, open(pin, "w"), indent=2)
        return hist, prov
    except Exception:
        return [], {}


def _item_gold_silver(hist: list[dict], prov: dict) -> dict | None:
    if not hist:
        return None
    cur = hist[-1]
    pct, since = percentile_in_history([(h["date"], h["value"]) for h in hist], float(cur["value"]))
    band = _cheap_band(pct)
    return {
        "id": "gold-silver",
        "name": "Gold ÷ silver price ratio",
        "kind": "commodity_ratio",
        "metric": "COMEX gold close ÷ silver close (monthly)",
        "value": cur["value"],
        "value_display": f"{cur['value']:.2f}",
        "unit": "ratio",
        "as_of": cur["date"],
        "percentile": round(float(pct), 1) if pct is not None else None,
        "history_window": _history_window_label(hist),
        "band": band,
        "band_label": _band_label(band),
        "source_provider": "Yahoo Finance",
        "source_name": "GC=F and SI=F",
        "source_url": prov.get("source_url") or "https://finance.yahoo.com/",
        "series_id": "Gold/silver ratio",
        "history_chart": {
            "points": chart_points_from_history(hist),
            "median": _median_history(hist),
            "window": "full",
        },
        "lower_is_cheaper": True,
        "note": "High ratio means gold is expensive relative to silver vs this history (not inflation-adjusted).",
    }


def load_value_context(cfg_dir: str) -> dict:
    path = os.path.join(cfg_dir, "data", "value_context.yaml")
    if not os.path.isfile(path):
        return {"items": {}}
    return yaml.safe_load(open(path)) or {"items": {}}


def attach_portfolio(item: dict) -> None:
    m = PORTFOLIO_MAP.get(item["id"]) or {}
    if m:
        item["portfolio_disclosure"] = m


def build_cheap_vs_history(site_data_dir: str, cfg: dict, *, fetch_allowed: bool = False) -> dict:
    indicators_path = os.path.join(site_data_dir, "indicators.json")
    indicators = json.load(open(indicators_path))
    by_id = {b["id"]: b for b in indicators.get("indicators") or []}

    items: list[dict] = []
    for slug, ind_id, title in INDICATOR_ITEMS:
        box = by_id.get(ind_id)
        if not box:
            continue
        full_hist = episode_points_for_indicator(cfg, slug, ind_id)
        if not full_hist and fetch_allowed:
            win = (box.get("windows") or {}).get("full") or {}
            # fallback only when fetching (sparklines are downsampled — not for episodes)
            pass
        item = _item_from_indicator(box, slug, title, full_hist)
        if not item:
            continue
        _attach_episodes(item, full_hist)
        attach_portfolio(item)
        items.append(item)

    gs_hist, gs_prov = _load_gold_silver(cfg, fetch_allowed)
    gs_item = _item_gold_silver(gs_hist, gs_prov)
    if gs_item:
        _attach_episodes(gs_item, gs_hist)
        attach_portfolio(gs_item)
        items.append(gs_item)

    items.sort(key=lambda x: (x.get("percentile") is None, x.get("percentile") or 50))

    ctx = load_value_context(cfg["_dir"])
    for it in items:
        it["context"] = (ctx.get("items") or {}).get(it["id"])

    return {
        "disclaimer": DISCLAIMER,
        "section_explainer": _rulebook_explainer(cfg),
        "generated_at": indicators.get("generated_at"),
        "items": items,
        "not_covered": NOT_COVERED,
        "method_note": (
            "Each row ranks within that item’s **full available monthly history** (window shown on the item). "
            "Percentile = empirical share of past readings **less than or equal to** today’s value "
            "(same ≤ rule as the indicators dashboard). Lower percentile ⇒ cheaper vs own past. "
            "Cheap episodes use expanding-window percentiles on the same full series; see each item for the episode rule."
        ),
        "source_terms_note": (
            "Shiller ie_data.xls: academic redistribution via shillerdata.com direct download (personal/research use). "
            "FRED series: public-domain US government data via fred.stlouisfed.org. "
            "Yahoo Finance COMEX futures: displayed under Yahoo terms (no redistribution of bulk history beyond this site’s pinned JSON)."
        ),
    }


def write_output(site_data_dir: str, payload: dict) -> str:
    out = os.path.join(site_data_dir, "cheap_vs_history.json")
    json.dump(payload, open(out, "w"), indent=2)
    return out