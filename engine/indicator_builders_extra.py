"""Specialized indicator builders used by indicators.build_all."""
import bisect
import datetime as dt

from indicator_math import (
    add_months,
    calendar_offset,
    changes_on_daily_series,
    changes_on_monthly_series,
    format_change,
    levels_by_calendar_month,
    month_key,
    parse_obs_date,
    value_on_or_before,
    yoy_from_monthly_levels,
)


def quarter_label(obs_date: str) -> str:
    y, m = int(obs_date[:4]), int(obs_date[5:7])
    return f"{y}-Q{(m - 1) // 3 + 1}"


def year_label(obs_date: str) -> str:
    return obs_date[:4]


def align_quarterly_ratio(num_sorted, den_sorted, *, num_scale=1.0, den_scale=1.0):
    dmap = dict(den_sorted)
    return [(d, 100.0 * (n * num_scale) / (dmap[d] * den_scale)) for d, n in num_sorted if d in dmap and dmap[d]]


def build_yoy_monthly_levels(fetch_fred, sorted_series, box_id, name, fred_id, explanation, category="rates"):
    levels, page, dl = fetch_fred(fred_id)
    by_month = levels_by_calendar_month(sorted_series(levels))
    yoy = yoy_from_monthly_levels(by_month)
    if not yoy:
        return None, "insufficient history for YoY"
    as_of, value = yoy[-1]
    ch_m, ch_y, _ = changes_on_monthly_series(yoy, as_of)
    return dict(
        id=box_id,
        category=category,
        name=name,
        value=round(value, 2),
        value_display=f"{value:.2f}%",
        as_of=as_of,
        frequency_label="Monthly",
        source_provider="FRED",
        source_name=f"FRED {fred_id}",
        source_url=page,
        series_id=fred_id,
        change_1m_label=format_change("1 mo", ch_m, unit="pp"),
        change_1y_label=format_change("1 yr", ch_y, unit="pp"),
        feeds_rules=False,
        info_only=True,
        explanation=explanation,
        _fred_hist=yoy,
        _provenance_series=yoy,
        _prov=(page, dl, fred_id),
    ), None


def build_levels_yoy_pct(fetch_fred, sorted_series, box_id, name, fred_id, explanation, category="rates"):
    """YoY % change in levels (e.g. Fed balance sheet WALCL)."""
    levels, page, dl = fetch_fred(fred_id)
    hist = sorted_series(levels)
    yoy_hist = []
    for d, v in hist:
        end = parse_obs_date(d)
        _, v0 = value_on_or_before(hist, end)
        _, vy = value_on_or_before(hist, calendar_offset(end, years=-1))
        if vy:
            yoy_hist.append((d, 100.0 * (v0 / vy - 1)))
    if len(yoy_hist) < 2:
        return None, "insufficient YoY history"
    as_of, value = yoy_hist[-1]
    ch_m, ch_y = changes_on_daily_series(yoy_hist, as_of)
    return dict(
        id=box_id,
        category=category,
        name=name,
        value=round(value, 2),
        value_display=f"{value:.2f}% YoY",
        as_of=as_of,
        frequency_label="Weekly (Fed H.4.1)",
        source_provider="FRED",
        source_name=f"FRED {fred_id}",
        source_url=page,
        series_id=fred_id,
        change_1m_label=format_change("1 mo", ch_m, unit="pp"),
        change_1y_label=format_change("1 yr", ch_y, unit="pp"),
        feeds_rules=False,
        info_only=True,
        explanation=explanation,
        formula_note=f"Year-on-year % change in FRED {fred_id} level.",
        _fred_hist=yoy_hist,
        _provenance_series=hist,
        _prov=(page, dl, fred_id),
    ), None


def build_buffett(fetch_fred, sorted_series, attach_context):
    eq, pe, de = fetch_fred("NCBEILQ027S")
    gdp, pg, dg = fetch_fred("GDP")
    hist = align_quarterly_ratio(sorted_series(eq), sorted_series(gdp), num_scale=1.0, den_scale=1.0)
    # NCBEILQ027S millions, GDP billions -> ratio = (eq/1000)/gdp * 100
    hist = align_quarterly_ratio(sorted_series(eq), sorted_series(gdp), num_scale=1 / 1000.0, den_scale=1.0)
    if not hist:
        return None, "could not align equities and GDP"
    as_of, value = hist[-1]
    ch_m, ch_y = changes_on_daily_series(hist, as_of)
    box = dict(
        id="buffett_indicator",
        category="valuation",
        name="US equities market cap ÷ GDP (Buffett-style)",
        value=round(value, 1),
        value_display=f"{value:.1f}% of GDP",
        as_of=quarter_label(as_of),
        frequency_label="Quarterly",
        source_provider="FRED",
        source_name="FRED NCBEILQ027S ÷ GDP",
        source_url=pg,
        source_links=[
            dict(label="FRED NCBEILQ027S", url=pe, provider="FRED"),
            dict(label="FRED GDP", url=pg, provider="FRED"),
        ],
        series_id="NCBEILQ027S/GDP",
        change_1m_label=format_change("1 qtr", ch_m, unit="pp"),
        change_1y_label=format_change("1 yr", ch_y, unit="pp"),
        feeds_rules=False,
        info_only=True,
        explanation=(
            "Market value of US corporate equities divided by nominal GDP — a coarse measure of how large "
            "the stock market is relative to the economy. Uses FRED series, not the Wilshire 5000."
        ),
        formula_note=(
            "100 × NCBEILQ027S (millions USD) ÷ (GDP (billions USD) × 1000). "
            "Differs from the popular Wilshire-total-market-cap version."
        ),
        _hist_for_windows=hist,
        _prov_extra=dict(equities=(pe, de, sorted_series(eq)), gdp=(pg, dg, sorted_series(gdp))),
    )
    attach_context(box, hist, value)
    return box, None


def build_corporate_debt_gdp(fetch_fred, sorted_series, attach_context):
    debt, pd, dd = fetch_fred("BCNSDODNS")
    gdp, pg, dg = fetch_fred("GDP")
    hist = align_quarterly_ratio(sorted_series(debt), sorted_series(gdp), num_scale=1 / 1000.0, den_scale=1.0)
    if not hist:
        return None, "could not align corporate debt and GDP"
    as_of, value = hist[-1]
    ch_m, ch_y = changes_on_daily_series(hist, as_of)
    box = dict(
        id="us_corporate_debt_gdp",
        category="debt",
        name="US nonfinancial corporate debt ÷ GDP",
        value=round(value, 1),
        value_display=f"{value:.1f}% of GDP",
        as_of=quarter_label(as_of),
        frequency_label="Quarterly",
        source_provider="FRED",
        source_name="FRED BCNSDODNS ÷ GDP",
        source_url=pd,
        source_links=[dict(label="FRED BCNSDODNS", url=pd), dict(label="FRED GDP", url=pg)],
        series_id="BCNSDODNS/GDP",
        change_1m_label=format_change("1 qtr", ch_m, unit="pp"),
        change_1y_label=format_change("1 yr", ch_y, unit="pp"),
        feeds_rules=False,
        info_only=True,
        explanation="Nonfinancial corporate debt securities and loans relative to nominal GDP.",
        formula_note="100 × BCNSDODNS (millions USD) ÷ (GDP (billions USD) × 1000).",
        _hist_for_windows=hist,
        _prov_extra=dict(debt=(pd, dd, sorted_series(debt)), gdp=(pg, dg, sorted_series(gdp))),
    )
    attach_context(box, hist, value)
    return box, None


def build_copper_gold_ratio(fetch_fred, fetch_yahoo_daily_chunked, sorted_series, attach_context):
    try:
        copper_m, pc, dc = fetch_fred("PCOPPUSDM")
        copper_hist = sorted_series(copper_m)
    except Exception:
        copper_hist = []
    gold_d, pg, dg = fetch_yahoo_daily_chunked("GC=F", start_year=2000)
    gold_hist = sorted_series(gold_d)
    if not copper_hist or not gold_hist:
        return None, "need both copper and gold history"
    ratio = []
    gold_by = dict(gold_hist)
    gold_keys = sorted(gold_by)
    for d, cu in copper_hist:
        j = bisect.bisect_right(gold_keys, d) - 1
        if j < 0:
            continue
        g = gold_by[gold_keys[j]]
        if g:
            ratio.append((d, cu / g))
    if len(ratio) < 12:
        return None, "too few aligned copper/gold months"
    as_of, value = ratio[-1]
    ch_m, ch_y = changes_on_daily_series(ratio, as_of)
    box = dict(
        id="copper_gold_ratio",
        category="commodities",
        name="Copper ÷ gold price ratio",
        value=round(value, 4),
        value_display=f"{value:.4f}",
        as_of=as_of,
        frequency_label="Monthly (copper FRED; gold daily)",
        source_provider="FRED + Yahoo",
        source_name="FRED PCOPPUSDM ÷ Yahoo GC=F",
        source_url=pc,
        source_links=[dict(label="FRED PCOPPUSDM", url=pc), dict(label="Yahoo GC=F", url=pg)],
        series_id="PCOPPUSDM/GC=F",
        change_1m_label=format_change("1 mo", ch_m, unit="pct"),
        change_1y_label=format_change("1 yr", ch_y, unit="pct"),
        feeds_rules=False,
        info_only=True,
        explanation="Industrial copper priced in USD per metric ton divided by COMEX gold USD/oz.",
        formula_note="Each month: FRED PCOPPUSDM ÷ last available Yahoo GC=F daily close on or before that date.",
        _hist_for_windows=ratio,
        _prov_extra=dict(copper=(pc, dc, copper_hist), gold=(pg, dg, gold_hist)),
    )
    attach_context(box, ratio, value, floor="2000-01")
    return box, None