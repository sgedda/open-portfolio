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

import re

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

MIN_PANEL_N = 10

HOW_WRITTEN = [
    "Sentences are assembled from fixed templates filled only with values in indicators.json (and linked panels).",
    "On the 6–12 month horizon, supportive means both the share of positive 12-month episodes and the 10th-percentile return "
    f"beat the unconditional baseline; headwind means both are worse; otherwise the label is neutral (mixed). Panels need n≥{MIN_PANEL_N}.",
    "Conditions with fewer than ten matched episodes are labelled not enough history and excluded from the horizon tally.",
    "Longer horizons still use slow valuation and macro percentile rules where no episode panel applies.",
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


def _baseline_12(n12):
    if not n12:
        return None
    return (n12.get("baseline") or {}).get("twelve_month")


def _fmt_n12(stat, horizon_words: str):
    if not stat:
        return None
    flag = " · low confidence" if stat.get("low_confidence") else ""
    return (
        f"in this panel, similar months saw median {stat['median']}% "
        f"12-month S&P 500 price return and {stat['pct_positive']}% positive episodes "
        f"(n={stat['n']}{flag}) over {horizon_words}"
    )


def _val_at(box, trailing: str = ""):
    """Value phrase without duplicating units already in value_display (e.g. 'pp')."""
    vd = (box.get("value_display") if box else None) or ""
    if trailing and not vd.endswith(trailing.strip()):
        return f"{vd} {trailing}".strip()
    return vd


def _stance_from_n12_twelve(stat, baseline_stat):
    if not stat or not baseline_stat:
        return None, None
    n = stat.get("n", 0)
    if n < MIN_PANEL_N:
        return (
            "not_enough_history",
            f"Matched episodes n={n} — below minimum {MIN_PANEL_N}; excluded from the horizon tally.",
        )
    pos_c, pos_b = stat.get("pct_positive"), baseline_stat.get("pct_positive")
    p10_c, p10_b = stat.get("p10"), baseline_stat.get("p10")
    if pos_c is None or pos_b is None or p10_c is None or p10_b is None:
        return None, None
    cmp = (
        f"Positive share {pos_c}% vs baseline {pos_b}%; "
        f"10th-percentile return {p10_c}% vs baseline {p10_b}% (n={n})."
    )
    pos_better = pos_c > pos_b
    p10_better = p10_c > p10_b
    pos_worse = pos_c < pos_b
    p10_worse = p10_c < p10_b
    if pos_better and p10_better:
        return "supportive", cmp
    if pos_worse and p10_worse:
        return "headwind", cmp
    return "neutral", f"Mixed vs baseline: {cmp}"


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
    stat = (c or {}).get("twelve_month")
    bl = _baseline_12(n12)
    br = _fmt_n12(stat, "12 months")
    stance, cmp = _stance_from_n12_twelve(stat, bl)
    if stance is None:
        stance = "neutral"
        why = f"VIX {_val_at(box)} as of {box['as_of']} — no 12-month panel match."
    else:
        why = f"VIX {_val_at(box)} as of {box['as_of']}. {cmp}"
    if br:
        why += f" {br[0].upper()}{br[1:]}."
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
    stat = (c or {}).get("twelve_month")
    bl = _baseline_12(n12)
    br = _fmt_n12(stat, "12 months")
    stance, cmp = _stance_from_n12_twelve(stat, bl)
    if stance is None:
        stance = "neutral"
        why = f"Open Portfolio fear & greed composite {score} ({label}) as of {as_of}."
    else:
        why = f"Open Portfolio fear & greed composite {score} ({label}) as of {as_of}. {cmp}"
    if br:
        why += f" {br[0].upper()}{br[1:]}."
    return _entry("Fear & Greed composite", pseudo, stance, why, br, id_override="fear_greed")


def _nfci_6_12(box, n12):
    c = _n12_cond(n12, "nfci")
    stat = (c or {}).get("twelve_month")
    bl = _baseline_12(n12)
    br = _fmt_n12(stat, "12 months")
    stance, cmp = _stance_from_n12_twelve(stat, bl)
    if stance is None:
        stance = "neutral"
        why = f"NFCI {_val_at(box)} as of {box['as_of']}."
    else:
        why = f"NFCI {_val_at(box)} as of {box['as_of']}. {cmp}"
    if br:
        why += f" {br[0].upper()}{br[1:]}."
    return _entry(box["name"], box, stance, why, br)


def _sahm_6_12(box, n12):
    c = _n12_cond(n12, "sahm")
    stat = (c or {}).get("twelve_month")
    bl = _baseline_12(n12)
    br = _fmt_n12(stat, "12 months")
    stance, cmp = _stance_from_n12_twelve(stat, bl)
    v = float(box["value"])
    ctx = (
        "at/above the 0.5 pp recession-watch threshold."
        if v >= 0.5
        else "low in the published series." if v < 0.2 else "between calm and threshold levels."
    )
    if stance is None:
        stance = "neutral"
        why = f"Sahm indicator {_val_at(box)} as of {box['as_of']} is {ctx}"
    else:
        why = f"Sahm indicator {_val_at(box)} as of {box['as_of']} is {ctx} {cmp}"
    if br:
        why += f" {br[0].upper()}{br[1:]}."
    return _entry(box["name"], box, stance, why, br)


def _t10y3m_6_12(box, n12):
    c = _n12_cond(n12, "t10y3m")
    stat = (c or {}).get("twelve_month")
    bl = _baseline_12(n12)
    br = _fmt_n12(stat, "12 months")
    stance, cmp = _stance_from_n12_twelve(stat, bl)
    v = float(box["value"])
    ctx = (
        "inverted — historically linked to late-cycle stress."
        if v < 0
        else "positive but not steep."
        if v < 1.0
        else "moderately steep versus recent decades."
    )
    if stance is None:
        stance = "neutral"
        why = f"10y−3m spread {_val_at(box)} as of {box['as_of']} is {ctx}"
    else:
        why = f"10y−3m spread {_val_at(box)} as of {box['as_of']} is {ctx} {cmp}"
    if br:
        why += f" {br[0].upper()}{br[1:]}."
    return _entry(box["name"], box, stance, why, br)


def _six_month_pct_from_label(label: str):
    import re

    m = re.search(r"6 mo:\s*([+-]?\d[\d.,]*)%", label or "")
    if not m:
        return None
    return float(m.group(1).replace(",", ""))


def _ratio_6m_6_12(box, n12, n12_id, supportive_when_rising: bool):
    del supportive_when_rising
    c = _n12_cond(n12, n12_id)
    stat = (c or {}).get("twelve_month")
    bl = _baseline_12(n12)
    br = _fmt_n12(stat, "12 months")
    label = (box.get("change_1m_label") or "").strip()
    stance, cmp = _stance_from_n12_twelve(stat, bl)
    if stance is None:
        stance = "neutral"
        why = f"{box['name']} {_val_at(box)} as of {box['as_of']} ({label})."
    else:
        why = f"{box['name']} {_val_at(box)} as of {box['as_of']} ({label}). {cmp}"
    if br:
        why += f" {br[0].upper()}{br[1:]}."
    return _entry(box["name"], box, stance, why, br)


def _baa_6_12(box, n12):
    c = _n12_cond(n12, "hy_spread")
    stat = (c or {}).get("twelve_month")
    bl = _baseline_12(n12)
    br = _fmt_n12(stat, "12 months") if c else None
    stance, cmp = _stance_from_n12_twelve(stat, bl)
    if stance is None:
        stance = "neutral"
        why = f"{box['name']} {_val_at(box)} as of {box['as_of']} is {box['state']} versus history."
    elif stance == "not_enough_history":
        why = f"{box['name']} {_val_at(box)} as of {box['as_of']}. {cmp}"
    else:
        why = f"{box['name']} {_val_at(box)} as of {box['as_of']}. {cmp}"
    if br:
        why += f" Panel detail: {br}."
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
        if not r or r.get("stance") == "not_enough_history":
            continue
        tally[r["stance"]].append(r)
    return tally


_EXCLUDED_MEASURE_LABELS = {
    "fear_greed": "Fear & Greed",
    "hy_spread": "Baa/HY spread",
    "baa_spread": "Baa/HY spread",
}


def _excluded_not_counted_line(rows):
    bits = []
    for r in rows or []:
        if not r or r.get("stance") != "not_enough_history":
            continue
        label = _EXCLUDED_MEASURE_LABELS.get(r.get("id") or "") or r.get("measure") or r.get("id")
        n = None
        why = r.get("why") or ""
        if "n=" in why:
            m = re.search(r"Matched episodes n=(\d+)", why)
            if m:
                n = m.group(1)
        bits.append(f"{label} (n={n})" if n else label)
    if not bits:
        return None
    return "Not counted, too little history: " + ", ".join(bits) + "."


def _latest_as_of(rows):
    dates = [r["as_of"] for r in rows if r.get("as_of")]
    return max(dates) if dates else ""


def _verb_singular_plural(n: int, singular: str, plural: str) -> str:
    return singular if n == 1 else plural


def _conclude(
    horizon_label,
    tally,
    extra_sentences: list[str],
    *,
    disagreement_closing: str | None = None,
):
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
        lean = _verb_singular_plural(s, "leans", "lean")
        point = _verb_singular_plural(h, "points", "point")
        tail = disagreement_closing or (
            "short-horizon fear and credit readings can diverge from slow valuation measures."
        )
        parts.append(
            f"Signals disagree: {sup_names} {lean} supportive while {head_names} {point} to headwinds — {tail}"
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
    if bl_n and bl.get("median") is not None:
        return (
            f"For comparison, across all {bl_n} past periods in the unconditional panel, "
            f"the S&P 500 had a median {bl['median']}% 12-month price return, "
            f"{bl['pct_positive']}% positive episodes, and a 10th-percentile return of {bl['p10']}%."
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
            stat = c.get("twelve_month")
            bl_stat = (n12.get("baseline") or {}).get("twelve_month")
            stance, cmp = _stance_from_n12_twelve(stat, bl_stat)
            if stance is None:
                stance = "neutral"
            pseudo = dict(id=cid, value_display=bucket, as_of=n12.get("as_of", ""))
            why = f"{title}: {bucket} (month-end {n12.get('as_of')})."
            if cmp:
                why += f" {cmp}"
            if br:
                why += f" {br[0].upper()}{br[1:]}."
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
            rows=rows_6_12,
            excluded_not_counted=_excluded_not_counted_line(rows_6_12),
            conclusion=_conclude(
                "next 6–12 months",
                tally_6,
                extra_6,
                disagreement_closing=(
                    "short-horizon fear and credit readings can diverge from slow valuation measures."
                ),
            ),
            horizon_note="Uses fast macro, credit, sentiment, and price-position measures; compare with slow valuation on longer horizons.",
        ),
        one_to_three_years=dict(
            id="one_to_three_years",
            title="1–3 years",
            tally=tally_1_3,
            rows=rows_1_3,
            excluded_not_counted=_excluded_not_counted_line(rows_1_3),
            conclusion=_conclude(
                "1–3 year",
                tally_1_3,
                [
                    "Inflation, labour, curve, and credit spreads here move faster than Shiller CAPE but slower than VIX.",
                ],
                disagreement_closing=(
                    "cyclical inflation, labour, and policy readings can disagree for quarters at a time."
                ),
            ),
            horizon_note="Business-cycle and policy mix — not tied to monthly fear spikes alone.",
        ),
        five_to_ten_years=dict(
            id="five_to_ten_years",
            title="5–10 years",
            tally=tally_5_10,
            rows=rows_5_10,
            excluded_not_counted=_excluded_not_counted_line(rows_5_10),
            conclusion=_conclude(
                "5–10 year",
                tally_5_10,
                [
                    "Valuation and balance-sheet measures dominate; they can look elevated for years while shorter horizons flicker supportive.",
                ],
                disagreement_closing=(
                    "valuation and real-yield measures can point in different directions for years."
                ),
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

    concl = horizons["six_twelve_months"]["conclusion"]
    summary = concl.split(". ")[0] + "." if concl else ""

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