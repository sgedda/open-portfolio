"""Specialized indicator builders used by indicators.build_all."""
import bisect
import datetime as dt

from indicator_frequency import apply_change_labels, changes_on_quarterly_series, yoy_weekly_exact_52w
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
    box = dict(
        id=box_id,
        category=category,
        name=name,
        value=round(value, 2),
        value_display=f"{value:.2f}%",
        as_of=as_of,
        frequency_label="Monthly",
        change_frequency="monthly",
        source_provider="FRED",
        source_name=f"FRED {fred_id}",
        source_url=page,
        series_id=fred_id,
        feeds_rules=False,
        info_only=True,
        explanation=explanation,
        _fred_hist=yoy,
        _provenance_series=yoy,
        _prov=(page, dl, fred_id),
    )
    apply_change_labels(box, ch_m=ch_m, ch_y=ch_y, unit="pp")
    return box, None


def build_levels_yoy_pct(fetch_fred, sorted_series, box_id, name, fred_id, explanation, category="rates"):
    """YoY % change in levels (e.g. Fed balance sheet WALCL)."""
    levels, page, dl = fetch_fred(fred_id)
    hist = sorted_series(levels)
    yoy_hist = yoy_weekly_exact_52w(hist) if fred_id == "WALCL" else []
    if not yoy_hist:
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
    box = dict(
        id=box_id,
        category=category,
        name=name,
        value=round(value, 2),
        value_display=f"{value:.2f}% YoY",
        as_of=as_of,
        frequency_label="Weekly (Fed H.4.1)",
        change_frequency="weekly" if fred_id == "WALCL" else "monthly",
        source_provider="FRED",
        source_name=f"FRED {fred_id}",
        source_url=page,
        series_id=fred_id,
        feeds_rules=False,
        info_only=True,
        explanation=explanation,
        formula_note=(
            f"Year-on-year % change in FRED {fred_id} level"
            + (" (exact 52 weekly observations back on levels)" if fred_id == "WALCL" else "")
            + "."
        ),
        _fred_hist=yoy_hist,
        _provenance_series=hist,
        _prov=(page, dl, fred_id),
    )
    apply_change_labels(box, ch_m=ch_m, ch_y=ch_y, unit="pp")
    return box, None


def _monthly_gold_avg(gold_daily_sorted):
    """Calendar-month average of daily gold closes."""
    buckets = {}
    counts = {}
    for d, v in gold_daily_sorted:
        ym = month_key(d)
        buckets[ym] = buckets.get(ym, 0.0) + v
        counts[ym] = counts.get(ym, 0) + 1
    return sorted((ym, buckets[ym] / counts[ym]) for ym in buckets)


def build_buffett(fetch_fred, sorted_series, attach_context, prov_meta):
    eq, pe, de = fetch_fred("NCBEILQ027S")
    gdp, pg, dg = fetch_fred("GDP")
    hist = align_quarterly_ratio(sorted_series(eq), sorted_series(gdp), num_scale=1.0, den_scale=1.0)
    # NCBEILQ027S millions, GDP billions -> ratio = (eq/1000)/gdp * 100
    hist = align_quarterly_ratio(sorted_series(eq), sorted_series(gdp), num_scale=1 / 1000.0, den_scale=1.0)
    if not hist:
        return None, "could not align equities and GDP"
    as_of, value = hist[-1]
    ch_m, ch_y = changes_on_quarterly_series(hist, as_of)
    box = dict(
        id="buffett_indicator",
        category="valuation",
        name="US nonfinancial corporate equity value ÷ GDP",
        value=round(value, 1),
        value_display=f"{value:.1f}% of GDP",
        as_of=quarter_label(as_of),
        frequency_label="Quarterly",
        change_frequency="quarterly",
        source_provider="FRED",
        source_name="FRED NCBEILQ027S ÷ GDP",
        source_url=pg,
        source_links=[
            dict(label="FRED NCBEILQ027S", url=pe, provider="FRED"),
            dict(label="FRED GDP", url=pg, provider="FRED"),
        ],
        series_id="NCBEILQ027S/GDP",
        feeds_rules=False,
        info_only=True,
        explanation=(
            "Nonfinancial corporate equity liabilities (market value) divided by nominal GDP — a FRED-based "
            "cousin of Warren Buffett’s “market cap to GDP” check, not the Wilshire 5000 version."
        ),
        formula_note=(
            "100 × NCBEILQ027S (millions USD) ÷ (GDP (billions USD) × 1000). "
            "Media “Buffett indicators” often use Wilshire total market cap ÷ GDP; we use Fed Z.1 corporate equities."
        ),
        _hist_for_windows=hist,
        _prov_extra=dict(
            equities=prov_meta("FRED", "NCBEILQ027S", pe, de, sorted_series(eq)),
            gdp=prov_meta("FRED", "GDP", pg, dg, sorted_series(gdp)),
        ),
    )
    apply_change_labels(box, ch_m=ch_m, ch_y=ch_y, unit="pp")
    attach_context(box, hist, value)
    return box, None


def build_corporate_debt_gdp(fetch_fred, sorted_series, attach_context, prov_meta):
    debt, pd, dd = fetch_fred("BCNSDODNS")
    gdp, pg, dg = fetch_fred("GDP")
    hist = align_quarterly_ratio(sorted_series(debt), sorted_series(gdp), num_scale=1 / 1000.0, den_scale=1.0)
    if not hist:
        return None, "could not align corporate debt and GDP"
    as_of, value = hist[-1]
    ch_m, ch_y = changes_on_quarterly_series(hist, as_of)
    box = dict(
        id="us_corporate_debt_gdp",
        category="debt",
        name="US nonfinancial corporate debt ÷ GDP",
        value=round(value, 1),
        value_display=f"{value:.1f}% of GDP",
        as_of=quarter_label(as_of),
        frequency_label="Quarterly",
        change_frequency="quarterly",
        source_provider="FRED",
        source_name="FRED BCNSDODNS ÷ GDP",
        source_url=pd,
        source_links=[dict(label="FRED BCNSDODNS", url=pd), dict(label="FRED GDP", url=pg)],
        series_id="BCNSDODNS/GDP",
        feeds_rules=False,
        info_only=True,
        explanation="Nonfinancial corporate debt securities and loans relative to nominal GDP.",
        formula_note="100 × BCNSDODNS (millions USD) ÷ (GDP (billions USD) × 1000).",
        _hist_for_windows=hist,
        _prov_extra=dict(
            debt=prov_meta("FRED", "BCNSDODNS", pd, dd, sorted_series(debt)),
            gdp=prov_meta("FRED", "GDP", pg, dg, sorted_series(gdp)),
        ),
    )
    apply_change_labels(box, ch_m=ch_m, ch_y=ch_y, unit="pp")
    attach_context(box, hist, value)
    return box, None


def build_copper_gold_ratio(fetch_fred, fetch_yahoo_daily_chunked, sorted_series, attach_context, prov_meta):
    try:
        copper_m, pc, dc = fetch_fred("PCOPPUSDM")
        copper_hist = sorted_series(copper_m)
    except Exception:
        copper_hist = []
    gold_d, pg, dg = fetch_yahoo_daily_chunked("GC=F", start_year=2000)
    gold_monthly = _monthly_gold_avg(sorted_series(gold_d))
    gold_m = dict(gold_monthly)
    if not copper_hist or not gold_monthly:
        return None, "need both copper and gold history"
    ratio = []
    for d, cu in copper_hist:
        ym = month_key(d)
        g = gold_m.get(ym)
        if g:
            ratio.append((ym, cu / g))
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
        frequency_label="Monthly",
        change_frequency="monthly",
        source_provider="FRED + Yahoo",
        source_name="FRED PCOPPUSDM ÷ monthly avg Yahoo GC=F",
        source_url=pc,
        source_links=[dict(label="FRED PCOPPUSDM", url=pc), dict(label="Yahoo GC=F", url=pg)],
        series_id="PCOPPUSDM/GC=F",
        feeds_rules=False,
        info_only=True,
        explanation="Industrial copper (USD/metric ton) divided by the calendar-month average COMEX gold close (USD/oz).",
        formula_note="Each month YYYY-MM: FRED PCOPPUSDM ÷ average of Yahoo GC=F daily closes in that month (same month for both legs).",
        _hist_for_windows=ratio,
        _prov_extra=dict(
            copper=prov_meta("FRED", "PCOPPUSDM", pc, dc, copper_hist),
            gold=prov_meta("Yahoo Finance", "GC=F", pg, dg, gold_monthly),
        ),
    )
    apply_change_labels(box, ch_m=ch_m, ch_y=ch_y, unit="pct")
    attach_context(box, ratio, value, floor="2000-01")
    return box, None


def build_yahoo_pair_ratio(
    fetch_yahoo_daily_chunked,
    sorted_series,
    attach_context,
    prov_meta,
    *,
    box_id,
    name,
    num_sym,
    den_sym,
    explanation,
    category="fear",
):
    num_d, pn, dn = fetch_yahoo_daily_chunked(num_sym, start_year=2000)
    den_d, pd, dd = fetch_yahoo_daily_chunked(den_sym, start_year=2000)
    num = dict(sorted_series(num_d))
    den = dict(sorted_series(den_d))
    dates = sorted(set(num) & set(den))
    ratio = [(d, num[d] / den[d]) for d in dates if den[d]]
    if len(ratio) < 200:
        return None, "insufficient aligned ratio history"
    as_of, value = ratio[-1]
    end = parse_obs_date(as_of)
    _, v6 = value_on_or_before(ratio, calendar_offset(end, months=-6))
    _, vy = value_on_or_before(ratio, calendar_offset(end, years=-1))
    ch_6 = 100.0 * (value / v6 - 1.0) if v6 else None
    ch_y = 100.0 * (value / vy - 1.0) if vy else None
    box = dict(
        id=box_id,
        category=category,
        name=name,
        value=round(value, 4),
        value_display=f"{value:.4f}",
        as_of=as_of,
        frequency_label="Daily",
        change_frequency="monthly",
        source_provider="Yahoo Finance",
        source_name=f"Yahoo {num_sym} ÷ {den_sym}",
        source_url=pn,
        source_links=[dict(label=num_sym, url=pn), dict(label=den_sym, url=pd)],
        series_id=f"{num_sym}/{den_sym}",
        change_1m_label=format_change("6 mo", ch_6, unit="pct"),
        change_1y_label=format_change("1 yr", ch_y, unit="pct"),
        feeds_rules=False,
        info_only=True,
        explanation=explanation,
        formula_note=f"Daily close ratio {num_sym}÷{den_sym}; 6-month change shown on the first change line.",
        _hist_for_windows=ratio,
        _prov_extra=dict(
            numerator=prov_meta("Yahoo Finance", num_sym, pn, dn, sorted_series(num_d)[-90:]),
            denominator=prov_meta("Yahoo Finance", den_sym, pd, dd, sorted_series(den_d)[-90:]),
        ),
    )
    attach_context(box, ratio, value, floor="2005-01")
    return box, None