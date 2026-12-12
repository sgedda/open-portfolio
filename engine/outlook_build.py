"""
Deterministic multi-horizon outlook from pinned indicator JSON.

TONE RULES (templates only — no free-form generation):
- Never oversell; use historically / in the past for base-rate statements.
- No predictions as fact; no buy/sell/expect language (MAR).
- Every number in prose must match a box value with as_of on that row.
- When citing episode panels, always show sample size n (and low-confidence flag).
- When signals conflict, name the conflict and which panel has the longer sample.
- Market-level context only — no single-security recommendations.
- Informational only; does not feed Open Portfolio trading rules (v2.2 unchanged).
"""

from __future__ import annotations

ESSAY_HREF = "/indicators/why-the-past-may-not-repeat/"

WHAT_WE_CANT_SEE = [
    dict(
        topic="Earnings estimate revisions",
        reason="Consensus forward earnings and revision breadth need licensed data (e.g. FactSet, IBES).",
    ),
    dict(
        topic="Equity put/call ratios and options positioning",
        reason="Full options-market positioning feeds are licensed; not in our free pinned set.",
    ),
    dict(
        topic="AAII and similar investor sentiment surveys",
        reason="Many survey indices restrict redistribution or sit behind paywalls.",
    ),
    dict(
        topic="Insider transactions and timely 13F detail",
        reason="Not republished here; filings are sparse and not a complete market picture.",
    ),
    dict(
        topic="NY Fed 12-month yield-curve recession probability",
        reason="Model output is not republished in this build; we use FRED T10Y3M instead.",
    ),
]

WHAT_WE_DONT_KNOW = [
    dict(
        topic="AI diffusion speed and capex payback",
        detail="Productivity and profits may lag or overshoot hardware spend; history offers few clean parallels.",
    ),
    dict(
        topic="Fiscal policy, tariffs, and industrial subsidies",
        detail="Rules can shift quickly and are not fully encoded in macro price series.",
    ),
    dict(
        topic="Geopolitics and oil supply shocks",
        detail="Energy prices are in our data, but timing and duration of shocks are not predictable from them alone.",
    ),
    dict(
        topic="Central-bank reaction functions",
        detail="Rates and liquidity depend on data we see only with lag and revision.",
    ),
    dict(
        topic="Liquidity and credit events",
        detail="Stress can rise fast in funding markets before it shows in monthly macro prints.",
    ),
    dict(
        topic="Elections and regime shifts",
        detail="Political outcomes matter for policy but are outside economic time series.",
    ),
    dict(
        topic="Structural breaks versus history",
        detail=f"Long percentiles may compare unlike eras; see {ESSAY_HREF} (perspective, not a forecast).",
    ),
]

HOW_WRITTEN = [
    "Sentences are assembled from fixed templates filled only with values in indicators.json (and linked panels).",
    "Supportive / neutral / headwind labels follow documented thresholds in outlook_build.py — not model opinions.",
    "Base-rate sentences use the next-12-months episode panel when a condition exists; otherwise percentile/state rules only.",
    "No probabilities are invented; scenarios list what to watch, not odds.",
    "This page does not change Open Portfolio rulebook v2.2 and is not investment advice.",
]


def _box(data, iid):
    for b in data.get("indicators") or []:
        if b.get("id") == iid:
            return b
    return None


def _n12_cond(n12, cid):
    if not n12:
        return None
    for c in n12.get("conditions") or []:
        if c.get("id") == cid:
            return c
    return None


def _fmt_n12(stat, horizon_words: str):
    if not stat:
        return None
    flag = " · low confidence" if stat.get("low_confidence") else ""
    return (
        f"in this panel, similar months saw median {stat['median']}% "
        f"12-month ^GSPC price return and {stat['pct_positive']}% positive episodes "
        f"(n={stat['n']}{flag}) over {horizon_words}"
    )


def _entry(measure, box, stance, why, base_rate_note=None, id_override=None):
    return dict(
        id=id_override or (box.get("id") if box else None),
        measure=measure,
        value_display=box.get("value_display") if box else None,
        as_of=box.get("as_of") if box else None,
        stance=stance,
        why=why,
        base_rate_note=base_rate_note,
    )


def _vix_6_12(box, n12):
    c = _n12_cond(n12, "vix")
    br = _fmt_n12((c or {}).get("twelve_month"), "12 months")
    st = box["state"]
    if st == "high":
        stance = "supportive"
        why = (
            f"VIX {box['value_display']} as of {box['as_of']} is high versus its own history — "
            "often associated with fear spikes."
        )
    elif st == "low":
        stance = "headwind"
        why = (
            f"VIX {box['value_display']} as of {box['as_of']} is low versus its own history — "
            "complacency can precede drawdowns in past episodes."
        )
    else:
        stance = "neutral"
        why = f"VIX {box['value_display']} as of {box['as_of']} is near typical levels."
    if br:
        why += f" {br.capitalize()}."
    return _entry(box["name"], box, stance, why, br)


def _fear_greed_6_12(data, n12):
    fg = data.get("fear_greed") or {}
    score = fg.get("composite")
    if score is None:
        return None
    label = fg.get("label") or "mid"
    as_of = fg.get("as_of") or (data.get("generated_at") or "")[:10]
    pseudo = dict(id="fear_greed", value_display=str(score), as_of=as_of)
    c = _n12_cond(n12, "fear_greed")
    br = _fmt_n12((c or {}).get("twelve_month"), "12 months")
    if score <= 35:
        stance, side = "supportive", "fear"
    elif score >= 65:
        stance, side = "headwind", "greed"
    else:
        stance, side = "neutral", "mid-range"
    why = f"Open Portfolio fear & greed composite {score} ({label}) as of {as_of} is on the {side} side of our scale."
    if br:
        why += f" {br.capitalize()}."
    return _entry("Fear & Greed composite", pseudo, stance, why, br, id_override="fear_greed")


def _nfci_6_12(box, n12):
    c = _n12_cond(n12, "nfci")
    br = _fmt_n12((c or {}).get("twelve_month"), "12 months")
    st = box["state"]
    if st == "high":
        stance = "headwind"
        why = f"NFCI {box['value_display']} as of {box['as_of']} is tight versus history (financial conditions restrictive)."
    elif st == "low":
        stance = "supportive"
        why = f"NFCI {box['value_display']} as of {box['as_of']} is loose versus history (easier financial conditions)."
    else:
        stance = "neutral"
        why = f"NFCI {box['value_display']} as of {box['as_of']} is near its historical average."
    if br:
        why += f" {br.capitalize()}."
    return _entry(box["name"], box, stance, why, br)


def _sahm_6_12(box, n12):
    c = _n12_cond(n12, "sahm")
    br = _fmt_n12((c or {}).get("twelve_month"), "12 months")
    v = float(box["value"])
    if v >= 0.5:
        stance = "headwind"
        why = (
            f"Sahm indicator {box['value_display']} pp as of {box['as_of']} is at/above the 0.5 pp "
            "threshold discussed in recession research."
        )
    elif v < 0.2:
        stance = "supportive"
        why = f"Sahm indicator {box['value_display']} pp as of {box['as_of']} is low — no rapid unemployment rise in the published series."
    else:
        stance = "neutral"
        why = f"Sahm indicator {box['value_display']} pp as of {box['as_of']} is between calm and rule-threshold levels."
    if br:
        why += f" {br.capitalize()}."
    return _entry(box["name"], box, stance, why, br)


def _t10y3m_6_12(box, n12):
    c = _n12_cond(n12, "t10y3m")
    br = _fmt_n12((c or {}).get("twelve_month"), "12 months")
    v = float(box["value"])
    if v < 0:
        stance = "headwind"
        why = f"10y−3m spread {box['value_display']} pp as of {box['as_of']} is inverted — historically linked to late-cycle stress."
    elif v < 1.0:
        stance = "neutral"
        why = f"10y−3m spread {box['value_display']} pp as of {box['as_of']} is positive but not steep."
    else:
        stance = "supportive"
        why = f"10y−3m spread {box['value_display']} pp as of {box['as_of']} is moderately steep versus recent decades."
    if br:
        why += f" {br.capitalize()}."
    return _entry(box["name"], box, stance, why, br)


def _six_month_pct_from_label(label: str):
    import re

    m = re.search(r"6 mo:\s*([+-]?\d[\d.,]*)%", label or "")
    if not m:
        return None
    return float(m.group(1).replace(",", ""))


def _ratio_6m_6_12(box, n12, n12_id, supportive_when_rising: bool):
    c = _n12_cond(n12, n12_id)
    br = _fmt_n12((c or {}).get("twelve_month"), "12 months")
    label = (box.get("change_1m_label") or "").strip()
    ch6 = _six_month_pct_from_label(label)
    st = box["state"]
    if supportive_when_rising and ch6 is not None:
        if ch6 > 2:
            stance = "supportive"
            why = f"{box['name']} {box['value_display']} as of {box['as_of']} ({label}) — ratio rose more than 2% over six months."
        elif ch6 < -2:
            stance = "headwind"
            why = f"{box['name']} {box['value_display']} as of {box['as_of']} ({label}) — ratio fell more than 2% over six months."
        else:
            stance = "neutral"
            why = f"{box['name']} {box['value_display']} as of {box['as_of']} ({label})."
    else:
        stance = "neutral" if st == "typical" else ("supportive" if st == "high" else "headwind")
        why = f"{box['name']} {box['value_display']} as of {box['as_of']} ({label})."
    if br:
        why += f" {br.capitalize()}."
    return _entry(box["name"], box, stance, why, br)


def _baa_6_12(box, n12):
    c = _n12_cond(n12, "hy_spread")
    br = _fmt_n12((c or {}).get("twelve_month"), "12 months") if c else None
    st = box["state"]
    if st == "high":
        stance = "headwind"
        why = (
            f"{box['name']} {box['value_display']} as of {box['as_of']} is wide versus history — "
            "investment-grade credit stress in this FRED series."
        )
    elif st == "low":
        stance = "supportive"
        why = f"{box['name']} {box['value_display']} as of {box['as_of']} is tight versus history — calmer credit in this series."
    else:
        stance = "neutral"
        why = f"{box['name']} {box['value_display']} as of {box['as_of']} is near typical."
    if br:
        why += f" The 6–12 month panel matches high-yield spread buckets: {br}."
    return _entry(box["name"], box, stance, why, br)


def _valuation_long(box, horizon_phrase: str):
    st = box["state"]
    if st == "high":
        stance = "headwind"
        why = (
            f"{box['name']} {box['value_display']} as of {box['as_of']} is high versus its history — "
            f"in the past, elevated long-horizon valuation has often been associated with lower forward {horizon_phrase} returns, "
            "though timing is poor."
        )
    elif st == "low":
        stance = "supportive"
        why = (
            f"{box['name']} {box['value_display']} as of {box['as_of']} is low versus its history — "
            f"past episodes with lower readings sometimes saw stronger subsequent {horizon_phrase} returns, with wide dispersion."
        )
    else:
        stance = "neutral"
        why = f"{box['name']} {box['value_display']} as of {box['as_of']} is near typical historical levels."
    return _entry(box["name"], box, stance, why)


def _macro_state(box, high_is_headwind: bool):
    st = box["state"]
    if st == "high":
        stance = "headwind" if high_is_headwind else "supportive"
    elif st == "low":
        stance = "supportive" if high_is_headwind else "headwind"
    else:
        stance = "neutral"
    why = f"{box['name']} {box['value_display']} as of {box['as_of']} is {st} versus its own history."
    return _entry(box["name"], box, stance, why)


def _split_tally(rows):
    tally = dict(supportive=[], neutral=[], headwind=[])
    for r in rows:
        if r:
            tally[r["stance"]].append(r)
    return tally


def _latest_as_of(rows):
    dates = [r["as_of"] for r in rows if r.get("as_of")]
    return max(dates) if dates else ""


def _conclude(horizon_label, tally, extra_sentences: list[str]):
    s, n, h = len(tally["supportive"]), len(tally["neutral"]), len(tally["headwind"])
    as_of = _latest_as_of(tally["supportive"] + tally["neutral"] + tally["headwind"])
    parts = [
        f"For the {horizon_label} horizon (readings through {as_of}), our rule tally counts "
        f"{s} supportive, {n} neutral, and {h} headwind measures among those listed below."
    ]
    parts.extend(extra_sentences)
    if s and h:
        sup_names = ", ".join(r["measure"] for r in tally["supportive"][:4])
        head_names = ", ".join(r["measure"] for r in tally["headwind"][:4])
        parts.append(
            f"Signals disagree: {sup_names} lean supportive while {head_names} lean as headwinds — "
            "short-horizon fear and credit readings can diverge from slow valuation measures."
        )
    elif h and not s:
        parts.append(
            f"Headwinds dominate on this horizon ({', '.join(r['measure'] for r in tally['headwind'][:5])}). "
            "The opposite case — past episodes with mixed readings — still saw wide return dispersion in the base-rate panel."
        )
    elif s and not h:
        parts.append(
            "Supportive readings outnumber headwinds in this tally; historically, that has not ruled out drawdowns over the next year."
        )
    parts.append("This conclusion is descriptive and rule-generated, not a forecast or positioning advice.")
    return " ".join(parts)


def _disagreement_note(n12, tally):
    if not n12:
        return None
    if not tally["supportive"] or not tally["headwind"]:
        return None
    bl = (n12.get("baseline") or {}).get("twelve_month") or {}
    bl_n = bl.get("n")
    best = None
    for r in tally["supportive"] + tally["headwind"]:
        c = _n12_cond(n12, r.get("id"))
        if not c:
            continue
        st = c.get("twelve_month") or c.get("six_month")
        if st and (best is None or st.get("n", 0) > best.get("n", 0)):
            best = st
    if best and bl_n:
        return (
            f"Where horizons conflict, the unconditional ^GSPC base rate uses n={bl_n}; "
            f"the largest condition panel shown here uses n={best.get('n')} for its matched episodes."
        )
    return None


def build_outlook(data):
    n12 = data.get("next_12_months")
    rows_6_12 = []
    for fn_args in (
        (_box(data, "vix"), _vix_6_12),
        (None, _fear_greed_6_12),
        (_box(data, "nfci"), _nfci_6_12),
        (_box(data, "sahm"), _sahm_6_12),
        (_box(data, "t10y3m_spread"), _t10y3m_6_12),
        (_box(data, "rsp_spy_relative"), lambda b, n: _ratio_6m_6_12(b, n, "rsp_spy_6m", True)),
        (_box(data, "xly_xlp_relative"), lambda b, n: _ratio_6m_6_12(b, n, "xly_xlp_6m", True)),
        (_box(data, "baa_spread"), _baa_6_12),
    ):
        if fn_args[0] is None:
            r = fn_args[1](data, n12)
        else:
            b = fn_args[0]
            if not b:
                continue
            r = fn_args[1](b, n12)
        if r:
            rows_6_12.append(r)
    for cid, title in (
        ("ma200", "S&P 500 vs 200-day average"),
        ("drawdown", "S&P 500 drawdown from 52-week high"),
    ):
        c = _n12_cond(n12, cid)
        if c and not c.get("skipped"):
            bucket = c.get("today_bucket")
            br = _fmt_n12(c.get("twelve_month"), "12 months")
            med12 = (c.get("twelve_month") or {}).get("median")
            bl_med = (n12.get("baseline") or {}).get("twelve_month", {}).get("median")
            if cid == "ma200" and bucket:
                stance = "supportive" if bucket.startswith("Above") else "headwind"
            elif med12 is not None and bl_med is not None:
                stance = "supportive" if med12 >= bl_med else "headwind"
            else:
                stance = "neutral"
            pseudo = dict(id=cid, value_display=bucket, as_of=n12.get("as_of", ""))
            why = f"{title}: {bucket} (month-end {n12.get('as_of')})."
            if br:
                why += f" {br.capitalize()}."
            rows_6_12.append(_entry(title, pseudo, stance, why, br, id_override=cid))

    tally_6 = _split_tally(rows_6_12)
    cape = _box(data, "cape")
    mismatch = []
    if cape and cape.get("state") == "high":
        mismatch.append(
            f"Shiller CAPE {cape['value_display']} as of {cape['as_of']} is a long-horizon valuation headwind "
            "even when short-term fear or breadth readings look supportive — CAPE is slow and not designed for 6–12 month timing."
        )
    extra_6 = list(mismatch)
    note = _disagreement_note(n12, tally_6)
    if note:
        extra_6.append(note)

    rows_1_3 = []
    for b, hi_bad in (
        (_box(data, "yield_curve"), True),
        (_box(data, "us_cpi_yoy"), True),
        (_box(data, "us_unemployment"), True),
        (_box(data, "baa_spread"), True),
        (_box(data, "fed_funds"), True),
        (_box(data, "oecd_cli_global"), False),
        (_box(data, "jobless_claims"), True),
    ):
        if b:
            rows_1_3.append(_macro_state(b, hi_bad))
    tally_1_3 = _split_tally(rows_1_3)

    rows_5_10 = []
    for b in (
        _box(data, "cape"),
        _box(data, "sp500_trailing_pe"),
        _box(data, "buffett_indicator"),
        _box(data, "cape_earnings_yield_spread"),
        _box(data, "us_household_debt_service"),
    ):
        if b:
            rows_5_10.append(_valuation_long(b, "5–10 year"))
    tally_5_10 = _split_tally(rows_5_10)

    horizons = dict(
        six_twelve_months=dict(
            id="six_twelve_months",
            title="Next 6–12 months",
            tally=tally_6,
            conclusion=_conclude("next 6–12 months", tally_6, extra_6),
            horizon_note="Uses fast macro, credit, sentiment, and price-position measures; compare with slow valuation on longer horizons.",
        ),
        one_to_three_years=dict(
            id="one_to_three_years",
            title="1–3 years",
            tally=tally_1_3,
            conclusion=_conclude(
                "1–3 year",
                tally_1_3,
                [
                    "Inflation, labour, curve, and credit spreads here move faster than Shiller CAPE but slower than VIX.",
                ],
            ),
            horizon_note="Business-cycle and policy mix — not tied to monthly fear spikes alone.",
        ),
        five_to_ten_years=dict(
            id="five_to_ten_years",
            title="5–10 years",
            tally=tally_5_10,
            conclusion=_conclude(
                "5–10 year",
                tally_5_10,
                [
                    "Valuation and balance-sheet measures dominate; they can look elevated for years while shorter horizons flicker supportive.",
                ],
            ),
            horizon_note="Anchored on Shiller CAPE and related slow valuation series per dashboard copy.",
        ),
    )

    scenarios = [
        dict(
            id="soft_landing",
            title="Soft landing (growth cools, inflation eases)",
            what_to_watch=[
                "Sahm rule stays below 0.5 pp; NFCI not persistently tight.",
                "US CPI YoY drifts toward typical historical bands without a payroll collapse.",
                "10y−3m spread stays positive; high-yield spreads not widening to crisis levels.",
                "VIX and fear & greed return toward mid-range after any spike.",
            ],
            confirming_ids=["sahm", "nfci", "us_cpi_yoy", "t10y3m_spread", "vix"],
        ),
        dict(
            id="recession",
            title="Recession or hard landing",
            what_to_watch=[
                "Sahm indicator at or above 0.5 pp.",
                "Inverted or flat 10y−3m spread with rising unemployment.",
                "NFCI tight; high-yield spreads wide versus recent years.",
                "S&P 500 below 200-day average with drawdown bucket deepening in the base-rate panel.",
                "VIX sustained in upper history band.",
            ],
            confirming_ids=["sahm", "t10y3m_spread", "nfci", "baa_spread", "vix", "drawdown"],
        ),
        dict(
            id="sticky_inflation",
            title="Sticky inflation / higher-for-longer rates",
            what_to_watch=[
                "US CPI YoY and core stickiness stay in upper historical percentiles.",
                "10-year yield 3-month change bucket 'Rose >0.5 pp' in the base-rate panel.",
                "Yield curve not steepening much even as inflation falls slowly.",
                "Cyclicals vs defensives ratio falling (XLY÷XLP weak) while oil may stay firm.",
            ],
            confirming_ids=["us_cpi_yoy", "yield_curve", "xly_xlp_relative", "wti_oil"],
        ),
    ]

    summary = horizons["six_twelve_months"]["conclusion"]
    if len(summary) > 320:
        summary = summary[:317] + "…"

    return dict(
        title="What it all adds up to",
        generated_at=data.get("generated_at"),
        rulebook_version="2.2",
        feeds_rules=False,
        informational_only=True,
        disclaimer=(
            "Rule-generated summary from public macro and market data. "
            "It does not feed Open Portfolio trading rules and is not investment advice."
        ),
        how_written=HOW_WRITTEN,
        essay_href=ESSAY_HREF,
        summary_blurb=summary,
        horizons=horizons,
        scenarios=scenarios,
        what_we_dont_know=WHAT_WE_DONT_KNOW,
        what_we_cant_see=WHAT_WE_CANT_SEE,
        outlook_href="/indicators/outlook/",
    )