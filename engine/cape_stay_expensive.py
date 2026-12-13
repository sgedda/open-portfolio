#!/usr/bin/env python3
"""Balanced 'why CAPE might stay expensive' note — stats from pinned Shiller + bitcoin sparkline."""
from __future__ import annotations

import json
import os
from typing import Any

from cheap_indicator_history import shiller_cape_monthly, _shiller_rows
from federal_debt_gdp import build_debt_gdp_chart

SHILLER_XLS = (
    "https://img1.wsimg.com/blobby/go/e5e77e0b-59d1-44d9-ab25-4763ac982e53/"
    "downloads/0d0587e6-7cac-4f90-aca1-314aab25f4ae/ie_data.xls"
)
# Independent online-price panels (MIT Billion Prices Project lineage); not a new data series in this repo.
BPP_REFERENCE = "https://www.pricestats.com/"


def _cape_stats(cfg: dict) -> dict[str, Any]:
    series = [(p["date"], float(p["value"])) for p in shiller_cape_monthly(cfg)]
    vals = [v for _, v in series]
    mean_all = sum(vals) / len(vals) if vals else 0.0
    since = [(d, v) for d, v in series if d >= "1990-01"]
    above = sum(1 for _, v in since if v > mean_all)
    pct_above = round(100.0 * above / len(since), 1) if since else None
    return dict(
        mean_cape_full_history=round(mean_all, 2),
        months_since_1990=len(since),
        pct_months_above_mean_since_1990=pct_above,
    )


def _sp_peak_trough_2022(cfg: dict) -> dict[str, Any]:
    prices = [
        (r["month"], float(r["price"]))
        for r in _shiller_rows(cfg)
        if isinstance(r.get("price"), (int, float)) and float(r["price"]) > 0
    ]
    window = [(d, v) for d, v in prices if d >= "2021-10" and d <= "2022-12"]
    if not window:
        return {}
    peak = max(window, key=lambda x: x[1])
    trough_candidates = [x for x in window if x[0] >= peak[0] and x[0].startswith("2022")]
    if not trough_candidates:
        trough_candidates = [x for x in window if x[0] >= peak[0]]
    trough = min(trough_candidates, key=lambda x: x[1])
    dd = round(100.0 * (trough[1] / peak[1] - 1.0), 1)
    return dict(
        shiller_price_peak_month=peak[0],
        shiller_price_trough_month=trough[0],
        shiller_price_peak_to_trough_pct_2022=dd,
    )


def _bitcoin_drawdown_2022(sparkline_path: str) -> dict[str, Any] | None:
    if not os.path.isfile(sparkline_path):
        return None
    raw = json.load(open(sparkline_path))
    btc = (raw.get("bitcoin") or {}).get("5y") or []
    pts = [(p["date"], float(p["value"])) for p in btc if p.get("value") is not None]
    window = [(d, v) for d, v in pts if d >= "2021-10" and d <= "2022-12"]
    if len(window) < 3:
        return None
    peak = max(window, key=lambda x: x[1])
    trough_candidates = [x for x in window if x[0] >= peak[0] and "2022" in x[0][:7]]
    if not trough_candidates:
        trough_candidates = [x for x in window if x[0] >= peak[0]]
    trough = min(trough_candidates, key=lambda x: x[1])
    dd = round(100.0 * (trough[1] / peak[1] - 1.0), 1)
    return dict(
        source="site/public/data/indicators/sparklines/commodities_fx.json (FRED CBBTCUSD / Yahoo BTC-USD)",
        peak_date=peak[0],
        trough_date=trough[0],
        peak_to_trough_pct=dd,
    )


def build_stay_expensive_note(cfg: dict, site_data_dir: str) -> dict[str, Any]:
    cape = _cape_stats(cfg)
    sp22 = _sp_peak_trough_2022(cfg)
    spark = os.path.join(site_data_dir, "indicators", "sparklines", "commodities_fx.json")
    btc22 = _bitcoin_drawdown_2022(spark)

    pct = cape["pct_months_above_mean_since_1990"]
    mean = cape["mean_cape_full_history"]
    sp_dd = sp22.get("shiller_price_peak_to_trough_pct_2022")

    for_bullets = [
        dict(
            text=(
                "A **policy backstop** argument: when growth wobbles, central banks have often cut rates and "
                "used balance-sheet tools, while governments have stepped up borrowing — easing financial conditions "
                "and supporting asset values even when headline inflation is hot."
            ),
            sources=[
                dict(
                    title="Federal Reserve — Monetary policy overview",
                    url="https://www.federalreserve.gov/monetarypolicy.htm",
                )
            ],
        ),
        dict(
            text=(
                "Easier **credit conditions** (when measured by broad financial-stress indices) and **lower real long yields** "
                "can justify higher equity multiples even when nominal GDP growth looks merely OK."
            ),
            sources=[
                dict(
                    title="Chicago Fed — National Financial Conditions Index (NFCI)",
                    url="https://www.chicagofed.org/publications/nfci/index",
                )
            ],
        ),
        dict(
            text=(
                f"**History on CAPE itself:** using pinned Shiller monthly CAPE, "
                f"**{pct}%** of months since January 1990 printed above the full-history mean "
                f"({mean}) — expensive versus the long arc of history has been the norm, not the exception."
            ),
            sources=[dict(title="Robert Shiller — ie_data.xls", url=SHILLER_XLS)],
        ),
        dict(
            text=(
                "An **AI / productivity & liquidity** argument (speculative): rapid productivity gains could keep "
                "**measured CPI** moderate while money and credit still expand — so central banks stay looser and "
                "liquidity shows up in **asset prices** (equities, housing, gold, bitcoin) because CPI baskets "
                "**exclude** owner-occupied housing and financial assets."
            ),
            sources=[
                dict(
                    title="Federal Reserve — inflation FAQs (what CPI measures)",
                    url="https://www.federalreserve.gov/faqs/economy_14419.htm",
                )
            ],
        ),
        dict(
            text=(
                "Claims that official CPI is **deliberately understated** are **mostly not supported** by independent "
                "checks that scrape large online price panels (e.g. MIT Billion Prices Project work comparing web prices "
                "to official indices). The stronger point for markets is narrower: **CPI is not an asset-price index**."
            ),
            sources=[
                dict(
                    title="PriceStats — MIT Billion Prices Project (independent online-price inflation checks)",
                    url=BPP_REFERENCE,
                )
            ],
        ),
        dict(
            text=(
                "Historical echoes (qualitative): the **late-1920s** productivity euphoria and the **late-1990s** "
                "tech boom both saw high valuations while inflation fears were subdued — until they were not."
            ),
            sources=[
                dict(
                    title="Essay — Why the past may not repeat",
                    url="/indicators/why-the-past-may-not-repeat/",
                )
            ],
        ),
    ]

    against: list[dict] = []
    if sp_dd is not None:
        against.append(
            dict(
                text=(
                    f"**2022 tightening episode:** Shiller S&P composite **price** (ie_data.xls) fell "
                    f"**{sp_dd}%** from {sp22['shiller_price_peak_month']} to {sp22['shiller_price_trough_month']} "
                    f"while policy rates rose — proof that expensive CAPE does not prevent drawdowns when inflation "
                    "forces restraint."
                ),
                sources=[dict(title="Robert Shiller — ie_data.xls (price column)", url=SHILLER_XLS)],
            )
        )
    against.extend(
        [
            dict(
                text=(
                    "**Japan after 1990** and **1929-era US** are reminders that ‘this time is different’ narratives "
                    "can end in long valuation resets — we do not pin a CAPE level to those episodes here."
                ),
                sources=[],
            ),
            dict(
                text=(
                    "**What would weaken the ‘stay expensive’ story:** broad **disinflation with tight money** "
                    "(prices and assets fall together), or **loose liquidity that fails to lift asset prices** "
                    "(e.g. AI optimism showing up as falling consumer prices while multiples still compress)."
                ),
                sources=[],
            ),
            dict(
                text=(
                    "**AI / CPI split — what would prove it wrong:** measured **goods/services inflation falling** "
                    "while policy stays tight, or asset prices stagnating **despite** expanding money/credit "
                    "(liquidity channel broken)."
                ),
                sources=[],
            ),
        ]
    )

    v23 = (
        "Open Portfolio v2.3 does not treat ‘expensive CAPE’ as a stop signal: the **§4b valuation brake** halves "
        "**drop-tranche** buy sizes while invested share is above the CAPE dial target — trimming how hard rules "
        "lean in, not switching them off."
    )

    debt_chart = build_debt_gdp_chart(cfg)

    return dict(
        title="Why it might stay expensive",
        framing=(
            "This is a **balanced argument** for discussion — not a forecast and not investment advice. "
            "It explains why CAPE can look rich for years even when policy or credit conditions shift."
        ),
        for_arguments=for_bullets,
        against_arguments=against,
        computed_stats={
            **cape,
            **sp22,
            **({"bitcoin_usd_2022": btc22} if btc22 else {}),
            "federal_debt_gdp_latest": debt_chart["latest"],
        },
        debt_gdp_chart=debt_chart,
        v23_brake_note=v23,
        last_reviewed="2026-12-13",
    )


def attach_to_cape_indicator(indicators: dict, note: dict) -> None:
    for box in indicators.get("indicators") or []:
        if box.get("id") == "cape":
            box["stay_expensive_note"] = note
            break


def enrich_cheap_and_indicators(site_data_dir: str, cfg: dict, cheap_payload: dict) -> dict:
    """Write cape_stay_expensive.json and attach note to US CAPE rows."""
    note = build_stay_expensive_note(cfg, site_data_dir)
    out = os.path.join(site_data_dir, "cape_stay_expensive.json")
    json.dump(note, open(out, "w"), indent=2)
    for it in cheap_payload.get("items") or []:
        if it.get("id") == "us-shiller-cape":
            it["stay_expensive_note"] = note
    indicators_path = os.path.join(site_data_dir, "indicators.json")
    if os.path.isfile(indicators_path):
        indicators = json.load(open(indicators_path))
        attach_to_cape_indicator(indicators, note)
        json.dump(indicators, open(indicators_path, "w"), indent=2)
    return note