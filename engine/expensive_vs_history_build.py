#!/usr/bin/env python3
"""Expensive-vs-history payload (≥80th percentile), derived from cheap_vs_history build."""
from __future__ import annotations

import json
import os

from cheap_indicator_history import chart_points_from_history, episode_points_for_indicator
from expensive_episodes import compute_expensive_episodes, expensive_episodes_compact

EXPENSIVE_PERCENTILE_MIN = 80.0

CAPE_FAMILY = frozenset({"us-shiller-cape", "us-trailing-pe", "us-buffett"})
_INDICATOR_SLUG_MAP = {
    "us-shiller-cape": ("us-shiller-cape", "cape"),
    "us-trailing-pe": ("us-trailing-pe", "sp500_trailing_pe"),
    "us-buffett": ("us-buffett", "buffett_indicator"),
    "gold-nominal": ("gold-nominal", "gold"),
    "brent-oil": ("brent-oil", "brent_oil"),
    "wti-oil": ("wti-oil", "wti_oil"),
    "gold-silver": ("gold-silver", "gold_silver_ratio"),
}
GOLD_ITEMS = frozenset({"gold-nominal", "gold-silver"})
OIL_ITEMS = frozenset({"brent-oil", "wti-oil"})

DISCLAIMER = (
    "Expensive vs this item’s own history is descriptive context only — not a recommendation to buy or sell "
    "and not a trigger in Open Portfolio’s fictional rules. Trim rules use caps and take-profit bands only."
)

GOLD_STAY_EXPENSIVE = (
    "Monetary-hedge framing: measured CPI can stay moderate while money, credit, and public debt keep rising — "
    "supporting gold as a non-sovereign store of value versus cash and financial assets (see gold thesis and "
    "pinned federal debt ÷ GDP on the CAPE stay-expensive note). Not a timing signal."
)

OIL_STAY_EXPENSIVE = (
    "Qualitative context only: oil prices embed geopolitical risk and OPEC+ supply management; "
    "World Bank Pink Sheet history shows long episodes of elevated nominal prices. "
    "We do not hold direct crude futures; energy exposure is via copper miners (COPX) and grid/power themes."
)


def _section_explainer(cfg: dict) -> dict:
    import rulebook_anchors

    rb = os.path.join(cfg["_dir"], "rulebook.md")
    trim_href = rulebook_anchors.href_for_subsection(rb, "Taking profits")
    return {
        "title": "Description, not a forecast",
        "body": (
            "Expensive vs its own past shows where today sits in history — it does **not** mean a fall is imminent. "
            "Markets can remain expensive for years."
        ),
        "rules_no_sell": (
            f"Open Portfolio’s fictional rules **do not sell because something looks expensive**. "
            f"[Trims]({trim_href}) fire only on **hard caps**, **take-profit bands**, and **rebalancing** rules — "
            "not on valuation percentiles alone. Rule 4b slows **buying**, not forced selling."
        ),
    }


def _structural_note(item: dict, stay_note: dict | None) -> dict:
    iid = item["id"]
    if iid in CAPE_FAMILY and stay_note:
        bullets = (stay_note.get("for_arguments") or [])[:2]
        return {
            "title": stay_note.get("title") or "Why it might stay expensive",
            "bullets": bullets,
            "full_note_href": "/indicators/cape/#stay-expensive" if iid == "us-shiller-cape" else None,
            "v23_brake_note": stay_note.get("v23_brake_note"),
        }
    if iid in GOLD_ITEMS:
        return {"title": "Why it might stay expensive", "summary": GOLD_STAY_EXPENSIVE, "bullets": []}
    if iid in OIL_ITEMS:
        return {"title": "Why it might stay expensive", "summary": OIL_STAY_EXPENSIVE, "bullets": []}
    return {"title": "Why it might stay expensive", "summary": "No dedicated structural note for this series.", "bullets": []}


def _portfolio_exposure(item: dict, rules_adding: set[str]) -> dict:
    disc = item.get("portfolio_disclosure") or {}
    holdings = list(disc.get("holdings") or [])
    adding = [h for h in holdings if h in rules_adding]
    return {
        "holdings": holdings,
        "rules_currently_adding": adding,
        "rules_adding_any": len(adding) > 0,
        "thesis": disc.get("thesis"),
        "note": disc.get("note"),
    }


def _full_history_points(cfg: dict, item: dict) -> list[dict]:
    iid = item["id"]
    slug, ind_key = _INDICATOR_SLUG_MAP.get(iid, (iid, item.get("series_id") or iid))
    return episode_points_for_indicator(cfg, slug, ind_key or slug)


def build_expensive_vs_history(
    cheap_payload: dict,
    cfg: dict,
    site_data_dir: str,
) -> dict:
    stay_path = os.path.join(site_data_dir, "cape_stay_expensive.json")
    stay_note = json.load(open(stay_path)) if os.path.isfile(stay_path) else None
    buy_path = os.path.join(site_data_dir, "buy_list_today.json")
    rules_adding: set[str] = set()
    if os.path.isfile(buy_path):
        bl = json.load(open(buy_path))
        for r in bl.get("rows") or []:
            if r.get("status_key") in ("ready", "waiting", "approaching"):
                rules_adding.add(r["instrument_id"])

    items: list[dict] = []
    for it in cheap_payload.get("items") or []:
        pct = it.get("percentile")
        if pct is None or float(pct) < EXPENSIVE_PERCENTILE_MIN:
            continue
        row = dict(it)
        full_hist = _full_history_points(cfg, it)
        ep = compute_expensive_episodes(full_hist)
        row["expensive_episodes"] = ep
        row["expensive_episodes_compact"] = expensive_episodes_compact(ep)
        row["structural_note"] = _structural_note(it, stay_note)
        row["portfolio_exposure"] = _portfolio_exposure(it, rules_adding)
        if it.get("id") in CAPE_FAMILY and stay_note and not row.get("stay_expensive_note"):
            row["stay_expensive_note"] = stay_note
        items.append(row)

    items.sort(key=lambda x: -(float(x.get("percentile") or 0)))

    return {
        "disclaimer": DISCLAIMER,
        "section_explainer": _section_explainer(cfg),
        "generated_at": cheap_payload.get("generated_at"),
        "method_note": (
            "Same full-history percentile method as [Cheap vs history](/cheap-vs-history/): "
            f"items at or above the **{EXPENSIVE_PERCENTILE_MIN:g}th** percentile of their own pinned series, "
            "sorted most expensive first. Expensive episodes use expanding-window percentiles ≥80."
        ),
        "source_terms_note": cheap_payload.get("source_terms_note"),
        "items": items,
        "not_covered": cheap_payload.get("not_covered"),
    }


def write_output(site_data_dir: str, payload: dict) -> str:
    out = os.path.join(site_data_dir, "expensive_vs_history.json")
    json.dump(payload, open(out, "w"), indent=2)
    return out