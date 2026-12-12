#!/usr/bin/env python3
"""Build cheap-vs-history payload for the Markets home page (descriptive only)."""
from __future__ import annotations

import json
import os
import statistics
from typing import Any

import yaml

from cheap_episodes import compute_cheap_episodes
from indicator_math import percentile_in_history, state_band

SECTION_EXPLAINER = {
    "title": "Description, not a forecast",
    "body": (
        "Cheap vs its own past tells you where today sits in history — it does **not** predict when prices will rise. "
        "Cheap markets can get cheaper and stay cheap for years."
    ),
    "quote": "Markets can stay irrational longer than you can stay solvent",
    "quote_attribution": "often attributed to John Maynard Keynes (attribution uncertain)",
    "rules_wait": (
        "Open Portfolio’s fictional rules are built to **wait**: no leverage, staged "
        "[drop tranches](/rulebook/#4-drop-buying-tranches) on deeper falls, and a "
        "[cash reserve](/rulebook/#6-the-reserve-and-the-overflow-sleeve) until signals fire — not a bet on immediate mean reversion."
    ),
}

HERE = os.path.dirname(os.path.abspath(__file__))
DISCLAIMER = (
    "Cheap vs this item’s own history is descriptive context only — not a recommendation to buy or sell. "
    "Some markets stay cheap for years when structural problems persist (value-trap risk)."
)

REGIONAL_MARKETS = [
    ("us-large-cape", "US large cap", "US Large"),
    ("us-small-cape", "US small cap", "US Small"),
    ("europe-cape", "Europe", "Europe"),
    ("japan-cape", "Japan", "Japan"),
    ("uk-cape", "United Kingdom", "United Kingdom"),
    ("em-cape", "Emerging markets", "Emerging Markets"),
    ("china-cape", "China", "China"),
    ("india-cape", "India", "India"),
]

INDICATOR_ITEMS = [
    ("us-shiller-cape", "cape", "US Shiller CAPE", "5y"),
    ("us-trailing-pe", "sp500_trailing_pe", "US trailing P/E (S&P 500)", "5y"),
    ("us-buffett", "buffett_indicator", "Buffett indicator (US)", "5y"),
    ("copper-gold", "copper_gold_ratio", "Copper ÷ gold ratio", "5y"),
    ("gold-nominal", "gold", "Gold (COMEX futures, USD)", "5y"),
    ("brent-oil", "brent_oil", "Brent crude oil", "5y"),
    ("wti-oil", "wti_oil", "WTI crude oil", "5y"),
]

NOT_COVERED = [
    {
        "name": "Frontier markets (aggregate)",
        "reason": "No reliable free published CAPE or P/E history for a frontier aggregate in our pinned sources.",
    },
    {
        "name": "Global sector P/E (e.g. tech, utilities)",
        "reason": "No free, citable long history series in the indicator pipeline; MSCI sector forward P/E is proprietary.",
    },
    {
        "name": "Regional forward P/E",
        "reason": "We do not republish third-party forward estimates (see site trailing P/E methodology).",
    },
]

PORTFOLIO_MAP = {
    "us-shiller-cape": {"holdings": ["CSPX", "CNDX"], "thesis": None, "note": "Feeds the fictional portfolio valuation dial (§5)."},
    "us-large-cape": {"holdings": ["CSPX"], "thesis": None},
    "us-small-cape": {"holdings": ["ZPRV"], "thesis": "value-regions-overflow"},
    "europe-cape": {"holdings": ["EUNK"], "thesis": None},
    "japan-cape": {"holdings": ["IJPA"], "thesis": None},
    "em-cape": {"holdings": ["EIMI"], "thesis": None},
    "china-cape": {"holdings": [], "thesis": None, "note": "China is inside the EM ETF; no dedicated China sleeve."},
    "india-cape": {"holdings": ["NDIA"], "thesis": "emerging-growth-india"},
    "uk-cape": {"holdings": [], "thesis": None},
    "copper-gold": {"holdings": ["COPX", "SGLD"], "thesis": "energy-transition-materials"},
    "gold-nominal": {"holdings": ["SGLD"], "thesis": "gold"},
    "gold-silver": {"holdings": ["SGLD"], "thesis": "gold"},
    "brent-oil": {"holdings": [], "thesis": "energy-transition-materials", "note": "Energy theme; no direct Brent futures holding."},
    "wti-oil": {"holdings": [], "thesis": None},
    "dxsv-cape": {"holdings": ["ZPRX"], "thesis": "value-regions-overflow"},
    "dmsv-cape": {"holdings": ["AVWS"], "thesis": "value-regions-overflow"},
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


def _load_spark(indicators_dir: str, group_id: str, ind_id: str, window: str) -> list[dict]:
    path = os.path.join(indicators_dir, "sparklines", f"{group_id}.json")
    if not os.path.isfile(path):
        return []
    data = json.load(open(path))
    series = (data.get(ind_id) or {}).get(window) or []
    return [{"date": p["date"], "value": float(p["value"])} for p in series]


def _item_from_indicator(box: dict, slug: str, title: str, window: str, spark: list[dict]) -> dict:
    win = (box.get("windows") or {}).get(window) or {}
    pct = win.get("percentile")
    if pct is None and spark:
        pct, _ = percentile_in_history([(p["date"], p["value"]) for p in spark], float(box["value"]))
    band = _cheap_band(float(pct) if pct is not None else None)
    span = win.get("span_label") or f"the last {window}"
    return {
        "id": slug,
        "name": title,
        "kind": "indicator",
        "metric": box.get("name"),
        "value": box.get("value"),
        "value_display": box.get("value_display"),
        "unit": box.get("unit", ""),
        "as_of": box.get("as_of"),
        "percentile": round(float(pct), 1) if pct is not None else None,
        "history_window": span,
        "band": band,
        "band_label": _band_label(band),
        "source_provider": box.get("source_provider"),
        "source_name": box.get("source_name"),
        "source_url": box.get("source_url"),
        "series_id": box.get("series_id"),
        "indicator_id": box.get("id"),
        "indicator_href": box.get("read_more_href") or f"/indicators/{box['id']}/",
        "history_chart": {"points": spark, "median": _median_history(spark), "window": window},
        "lower_is_cheaper": True,
    }


def _item_from_regional(slug: str, title: str, market: str, row: dict, meta: dict) -> dict:
    pct = float(row["percentile"])
    band = _cheap_band(pct)
    return {
        "id": slug,
        "name": title,
        "kind": "regional_cape",
        "metric": "Research Affiliates CAPE (via Portfolio Lab)",
        "value": row["cape"],
        "value_display": f"{row['cape']:.1f}",
        "unit": "CAPE ratio",
        "as_of": meta.get("portfoliolab_as_of", ""),
        "percentile": round(pct, 1),
        "history_window": "each market’s full history (Research Affiliates, republished on Portfolio Lab)",
        "band": band,
        "band_label": _band_label(band),
        "source_provider": "Research Affiliates / Portfolio Lab",
        "source_name": "Portfolio Lab Global CAPE tool",
        "source_url": "https://www.portfoliolab.app/tools/global-cape-valuations",
        "series_id": f"RA CAPE — {market}",
        "hist_median": row.get("hist_median"),
        "hist_min": row.get("hist_min"),
        "hist_max": row.get("hist_max"),
        "history_chart": {
            "points": [],
            "median": row.get("hist_median"),
            "window": "snapshot",
            "note": "Time series not republished; chart shows long-run min / median / max and today’s CAPE from the same source.",
        },
        "lower_is_cheaper": True,
    }


def _load_gold_silver(data_dir: str, indicators_dir: str, fetch_allowed: bool) -> tuple[list[dict], dict]:
    pin = os.path.join(data_dir, "gold_silver_ratio_history.json")
    if os.path.isfile(pin):
        j = json.load(open(pin))
        return j.get("history") or [], j.get("provenance") or {}
    if not fetch_allowed:
        return [], {}
    try:
        from indicators import fetch_yahoo_daily_chunked, sorted_series  # type: ignore

        gold_d, _, _ = fetch_yahoo_daily_chunked("GC=F", start_year=2000)
        silver_d, ps, ds = fetch_yahoo_daily_chunked("SI=F", start_year=2000)
        gm = {}
        for d, v in sorted_series(gold_d):
            gm[d[:7]] = float(v)
        hist = []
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


def _item_gold_silver(hist: list[dict], prov: dict, meta: dict) -> dict | None:
    if not hist:
        return None
    cur = hist[-1]
    pct, since = percentile_in_history([(h["date"], h["value"]) for h in hist], float(cur["value"]), "2000-01")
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
        "history_window": f"monthly ratio since {since}",
        "band": band,
        "band_label": _band_label(band),
        "source_provider": "Yahoo Finance",
        "source_name": "GC=F and SI=F",
        "source_url": prov.get("source_url") or "https://finance.yahoo.com/",
        "series_id": "Gold/silver ratio",
        "history_chart": {"points": hist[-120:], "median": _median_history(hist), "window": "full"},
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
    indicators_sub = os.path.join(site_data_dir, "indicators")
    regional_path = os.path.join(cfg["_data"], "valuation", "regional", "regional_reading.json")
    if not os.path.isfile(regional_path):
        regional_path = os.path.join(cfg["_data"], "regional_valuation.json")
    regional = json.load(open(regional_path)) if os.path.isfile(regional_path) else {}
    pl = regional.get("portfoliolab") or {}

    items: list[dict] = []
    for slug, ind_id, title, window in INDICATOR_ITEMS:
        box = by_id.get(ind_id)
        if not box:
            continue
        gid = box.get("group_id", "valuation")
        spark = _load_spark(indicators_sub, gid, ind_id, window)
        episode_pts = _load_spark(indicators_sub, gid, ind_id, "full")
        if len(spark) < 8:
            episode_pts = _load_spark(indicators_sub, gid, ind_id, "full") or episode_pts
            spark = episode_pts or spark
        if len(episode_pts) < len(spark):
            episode_pts = spark
        item = _item_from_indicator(box, slug, title, window, spark)
        _attach_episodes(item, episode_pts)
        attach_portfolio(item)
        items.append(item)

    for slug, title, market in REGIONAL_MARKETS:
        row = pl.get(market)
        if not row:
            continue
        item = _item_from_regional(slug, title, market, row, regional)
        item["cheap_episodes"] = {
            "available": False,
            "reason": "No dated history series pinned for this market; percentile comes from the provider’s table only.",
        }
        attach_portfolio(item)
        items.append(item)

    for slug, title, market in [
        ("dmsv-cape", "Developed markets small cap", "Developed Markets Small"),
        ("dxsv-cape", "Europe / dev ex-US small cap", "Dev ex US Small"),
    ]:
        row = pl.get(market)
        if row:
            item = _item_from_regional(slug, title, market, row, regional)
            item["cheap_episodes"] = {
                "available": False,
                "reason": "No dated history series pinned for this market; percentile comes from the provider’s table only.",
            }
            attach_portfolio(item)
            items.append(item)

    gs_hist, gs_prov = _load_gold_silver(cfg["_data"], site_data_dir, fetch_allowed)
    gs_item = _item_gold_silver(gs_hist, gs_prov, regional)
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
        "section_explainer": SECTION_EXPLAINER,
        "generated_at": regional.get("fetched_at") or indicators.get("generated_at"),
        "regional_source_as_of": regional.get("portfoliolab_as_of"),
        "items": items,
        "not_covered": NOT_COVERED,
        "method_note": (
            "Percentiles use the empirical share of historical readings less than or equal to today’s value "
            "(same approach as the indicators dashboard). For CAPE and P/E, a **low** percentile means cheaper vs past. "
            "Regional CAPE percentiles are taken from Research Affiliates tables republished on Portfolio Lab (not recomputed here). "
            "Tie-break when sorting: lower percentile first; missing percentiles last."
        ),
    }


def write_output(site_data_dir: str, payload: dict) -> str:
    out = os.path.join(site_data_dir, "cheap_vs_history.json")
    json.dump(payload, open(out, "w"), indent=2)
    return out