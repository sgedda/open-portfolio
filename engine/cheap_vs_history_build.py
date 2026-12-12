#!/usr/bin/env python3
"""Build cheap-vs-history payload for the Markets home page (descriptive only)."""
from __future__ import annotations

import json
import os
import statistics
from typing import Any

import yaml

from cheap_episodes import compute_cheap_episodes
from cheap_indicator_history import chart_points_from_history, episode_points_for_indicator
from indicator_math import percentile_in_history, state_band
from world_bank_pink_sheet import PINK_SHEET_DOC, LICENSE, load_pinned_world_bank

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

DASHBOARD_ALIGNED = (
    ("us-shiller-cape", "cape", "US Shiller CAPE"),
    ("us-trailing-pe", "sp500_trailing_pe", "US trailing P/E (S&P 500)"),
    ("us-buffett", "buffett_indicator", "Buffett indicator (US)"),
)

DERIVED_WB_SERIES = frozenset({"copper_gold_ratio", "gold_silver_ratio"})

WORLD_BANK_ITEMS = (
    ("copper-gold", "copper_gold_ratio", "Copper ÷ gold ratio", "ratio"),
    ("gold-nominal", "gold", "Gold (nominal, World Bank)", "$/troy oz"),
    ("brent-oil", "brent_oil", "Brent crude oil", "$/bbl"),
    ("wti-oil", "wti_oil", "WTI crude oil", "$/bbl"),
    ("gold-silver", "gold_silver_ratio", "Gold ÷ silver price ratio", "ratio"),
)

INDICATORS_DASHBOARD_IDS = {x[1] for x in DASHBOARD_ALIGNED}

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

def _portfolio_map(cfg: dict) -> dict:
    import rulebook_anchors

    rb = os.path.join(cfg["_dir"], "rulebook.md")
    dial_href = rulebook_anchors.href_for_subsection(rb, "invested-share dial")
    return {
    "us-shiller-cape": {
        "holdings": ["CSPX", "CNDX"],
        "thesis": None,
        "rulebook_href": dial_href,
        "note": "Feeds the fictional portfolio valuation dial (§5).",
    },
    "us-trailing-pe": {
        "holdings": ["CSPX", "CNDX", "EUNK", "EIMI"],
        "thesis": None,
        "rulebook_href": dial_href,
        "note": "Relates to our US / global equity core sleeves.",
    },
    "us-buffett": {
        "holdings": ["CSPX", "CNDX", "EUNK", "EIMI"],
        "thesis": None,
        "rulebook_href": dial_href,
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
    "wti-oil": {
        "holdings": [],
        "thesis": None,
        "note": "No direct crude-oil holding in the fictional portfolio; shown for macro context only.",
    },
    }


PORTFOLIO_MAP: dict = {}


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


def _dashboard_source_label(box: dict) -> str:
    """Human-readable data source line from the indicators dashboard box."""
    name = (box.get("source_name") or "").strip()
    if name:
        return name
    measure = ((box.get("read_more") or {}).get("measure") or "").strip()
    if measure:
        return measure.rstrip(".")
    provider = (box.get("source_provider") or "").strip()
    series = (box.get("series_id") or "").strip()
    if provider and series:
        return f"{provider} {series}"
    return provider or "see indicator page"


def _indicator_link_label_world_bank(dash_box: dict | None) -> str | None:
    if not dash_box:
        return None
    return f"Related indicator on the dashboard (different source: {_dashboard_source_label(dash_box)})"


def _format_value_display(value: float, unit: str) -> str:
    if unit == "ratio":
        return f"{float(value):.2f}"
    v = float(value)
    if abs(v) >= 1000:
        return f"{v:,.2f}".rstrip("0").rstrip(".")
    if abs(v) >= 100:
        return f"{v:,.1f}".rstrip("0").rstrip(".")
    return f"{v:,.2f}"


def _median_history(points: list[dict]) -> float | None:
    vals = [float(p["value"]) for p in points if p.get("value") is not None]
    if not vals:
        return None
    return round(statistics.median(vals), 4)


def _history_window_label(hist: list[dict], *, quarterly: bool = False) -> str:
    if not hist:
        return "full available history"
    first = hist[0]["date"][:7] if len(hist[0]["date"]) >= 7 else hist[0]["date"]
    unit = "quarterly" if quarterly else "monthly"
    return f"full history since {first[:4]} ({len(hist)} {unit} points)"


def _dashboard_full(box: dict) -> tuple[float | None, str | None]:
    full = (box.get("windows") or {}).get("full") or {}
    if not full.get("available"):
        return None, None
    pct = full.get("percentile")
    return (float(pct) if pct is not None else None), full.get("span_label")


def _episode_count_phrase(n: int) -> str:
    return f"{n} episode" if n == 1 else f"{n} episodes"


def _attach_episodes(item: dict, episode_points: list[dict]) -> None:
    item["cheap_episodes"] = compute_cheap_episodes(episode_points)
    ep = item["cheap_episodes"]
    if ep.get("available") and ep.get("episode_count", 0) > 0:
        item["cheap_episodes_compact"] = (
            f"Cheap lasted up to {ep['longest_duration_months']} mo (median {ep['median_duration_months']} mo, "
            f"{_episode_count_phrase(ep['episode_count'])})"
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
    *,
    quarterly: bool = False,
) -> dict | None:
    if not full_hist:
        return None
    value = box.get("value")
    if value is None:
        value = full_hist[-1]["value"]
    dash_pct, dash_span = _dashboard_full(box)
    if dash_pct is not None:
        pct, window = dash_pct, dash_span or _history_window_label(full_hist, quarterly=quarterly)
    else:
        pct, _ = percentile_in_history(
            [(p["date"], p["value"]) for p in full_hist], float(value), start_ym=None
        )
        window = _history_window_label(full_hist, quarterly=quarterly)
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
        "history_window": window,
        "percentile_source": "indicators_dashboard_full" if dash_pct is not None else "pinned_series",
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
        "indicator_link_label": "Same series on the indicators dashboard",
    }


def _item_from_world_bank(
    slug: str,
    series_key: str,
    title: str,
    unit: str,
    full_hist: list[dict],
    wb: dict,
    dash_box: dict | None,
) -> dict | None:
    if not full_hist:
        return None
    cur = full_hist[-1]
    pct, _ = percentile_in_history(
        [(p["date"], p["value"]) for p in full_hist], float(cur["value"]), start_ym=None
    )
    band = _cheap_band(pct)
    prov = wb.get("provenance") or {}
    dash_pct = None
    if dash_box:
        dash_pct, _ = _dashboard_full(dash_box)
    note = (
        "Percentile uses pinned World Bank Pink Sheet history (CC BY 4.0). "
        "The indicators dashboard may use a different data vendor for the same concept, so percentiles can differ."
    )
    if dash_pct is not None and round(float(dash_pct), 1) != round(float(pct or 0), 1):
        note += f" Indicators dashboard full-history percentile (other source): {dash_pct}."
    item = {
        "id": slug,
        "name": title,
        "kind": "commodity_wb",
        "metric": title,
        "value": cur["value"],
        "value_display": _format_value_display(cur["value"], unit),
        "unit": unit,
        "as_of": cur["date"],
        "percentile": round(float(pct), 1) if pct is not None else None,
        "history_window": _history_window_label(full_hist),
        "band": band,
        "band_label": _band_label(band),
        "source_provider": "World Bank",
        "source_name": prov.get("source_name") or "World Bank Pink Sheet",
        "source_url": prov.get("source_url") or PINK_SHEET_DOC,
        "series_id": series_key,
        "indicator_href": (dash_box.get("read_more_href") or f"/indicators/{series_key}/") if dash_box else None,
        "history_chart": {
            "points": chart_points_from_history(full_hist),
            "median": _median_history(full_hist),
            "window": "full",
        },
        "lower_is_cheaper": True,
        "license_note": LICENSE,
        "note": note,
        "percentile_source": "world_bank_pink_sheet",
    }
    if series_key in DERIVED_WB_SERIES:
        item["license_note"] = "Ratio computed by Open Portfolio from World Bank data (modified)."
    link_label = _indicator_link_label_world_bank(dash_box)
    if link_label:
        item["indicator_link_label"] = link_label
    return item


def load_value_context(cfg_dir: str) -> dict:
    path = os.path.join(cfg_dir, "data", "value_context.yaml")
    if not os.path.isfile(path):
        return {"items": {}}
    return yaml.safe_load(open(path)) or {"items": {}}


def attach_portfolio(item: dict, pmap: dict) -> None:
    m = pmap.get(item["id"]) or {}
    if m:
        item["portfolio_disclosure"] = m


def build_cheap_vs_history(site_data_dir: str, cfg: dict, *, fetch_allowed: bool = False) -> dict:
    global PORTFOLIO_MAP
    PORTFOLIO_MAP = _portfolio_map(cfg)
    indicators_path = os.path.join(site_data_dir, "indicators.json")
    indicators = json.load(open(indicators_path))
    by_id = {b["id"]: b for b in indicators.get("indicators") or []}
    wb = load_pinned_world_bank(cfg)

    items: list[dict] = []
    for slug, ind_id, title in DASHBOARD_ALIGNED:
        box = by_id.get(ind_id)
        if not box:
            continue
        full_hist = episode_points_for_indicator(cfg, slug, ind_id)
        quarterly = ind_id == "buffett_indicator"
        item = _item_from_indicator(box, slug, title, full_hist, quarterly=quarterly)
        if not item:
            continue
        _attach_episodes(item, full_hist)
        attach_portfolio(item, PORTFOLIO_MAP)
        items.append(item)

    for slug, series_key, title, unit in WORLD_BANK_ITEMS:
        full_hist = episode_points_for_indicator(cfg, slug, series_key)
        dash_id = series_key.replace("_ratio", "_ratio")
        dash_box = by_id.get(series_key)
        item = _item_from_world_bank(slug, series_key, title, unit, full_hist, wb, dash_box)
        if not item:
            continue
        _attach_episodes(item, full_hist)
        attach_portfolio(item, PORTFOLIO_MAP)
        items.append(item)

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
            f"Commodity prices: World Bank Pink Sheet ({LICENSE}; {PINK_SHEET_DOC}). "
            "Copper/gold and gold/silver ratios are computed by Open Portfolio from those series (modified). "
            "This page does not fetch or republish Yahoo-derived price history."
        ),
    }


def write_output(site_data_dir: str, payload: dict) -> str:
    out = os.path.join(site_data_dir, "cheap_vs_history.json")
    json.dump(payload, open(out, "w"), indent=2)
    return out