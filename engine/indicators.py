#!/usr/bin/env python3
"""Fetch macro indicators (FRED, Shiller, Yahoo) and build site/public/data/indicators.json."""
import bisect
import csv
import datetime as dt
import io
import json
import math
import os
import subprocess
import sys
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

TZ = ZoneInfo("UTC")
SHILLER_URL = (
    "https://img1.wsimg.com/blobby/go/e5e77e0b-59d1-44d9-ab25-4763ac982e53/"
    "downloads/0d0587e6-7cac-4f90-aca1-314aab25f4ae/ie_data.xls"
)
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
FRED_PAGE = "https://fred.stlouisfed.org/series/{series_id}"
SHILLER_PAGE = "https://www.shillerdata.com/ie_data.htm"
YAHOO_QUOTE = "https://finance.yahoo.com/quote/{symbol}/"
YAHOO_CHART = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range={range}&interval=1d"
YAHOO_CHART_PERIOD = (
    "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&period1={period1}&period2={period2}"
)
RIKSBANK_PAGE = "https://www.riksbank.se/en-gb/statistics/swea/"
RIKSBANK_API = "https://api.riksbank.se/swea/v1/Observations/SECBREPOEFF/{start}/{end}"

from indicator_math import (
    add_months,
    calendar_offset,
    changes_on_daily_series,
    changes_on_monthly_series,
    format_change,
    history_start_year,
    levels_by_calendar_month,
    month_key,
    parse_obs_date,
    pct_label,
    percentile_in_history,
    state_band,
    value_at_calendar_month,
    value_on_or_before,
    yoy_from_monthly_levels,
)
from indicator_export import export_indicator_payload
from indicator_frequency import apply_change_labels, attach_changes_for_box
from indicator_windows import attach_indicator_windows, vs_avg_unit_for_box
from fear_greed_build import build_fear_greed
from next_12_months_build import build_next_12_months
from outlook_build import build_outlook
from indicators_build import run_build_all
from rulebook_anchors import href_for_subsection


def utc_now():
    return dt.datetime.now(TZ).strftime("%Y-%m-%dT%H:%M:%SZ")


_BUILD_FETCHED_AT = None


def fetch_fred(series_id):
    download_url = FRED_CSV.format(series_id=series_id)
    with urllib.request.urlopen(download_url, timeout=120) as r:
        text = r.read().decode("utf-8", errors="replace")
    rows = list(csv.reader(io.StringIO(text)))
    out = {}
    for row in rows[1:]:
        if len(row) < 2 or row[1] in ("", "."):
            continue
        out[row[0]] = float(row[1])
    return out, FRED_PAGE.format(series_id=series_id), download_url


def _parse_yahoo_chart(json_text, into: dict):
    j = json.loads(json_text)
    res = j.get("chart", {}).get("result")
    if not res:
        return
    closes = res[0]["indicators"]["quote"][0]["close"]
    ts = res[0]["timestamp"]
    for t, c in zip(ts, closes):
        if c is not None:
            d = dt.datetime.fromtimestamp(t, TZ).strftime("%Y-%m-%d")
            into[d] = float(c)


def fetch_yahoo_daily(symbol, range="max"):
    url = YAHOO_CHART.format(symbol=symbol.replace("=", "%3D"), range=range)
    r = subprocess.run(
        ["curl", "-sL", "-m", "90", "-A", "Mozilla/5.0", url],
        capture_output=True,
        text=True,
    )
    out = {}
    _parse_yahoo_chart(r.stdout, out)
    return out, YAHOO_QUOTE.format(symbol=symbol), url


def fetch_yahoo_daily_chunked(symbol, start_year=2000):
    """Daily bars via period1/period2 (range=max often returns monthly)."""
    sym = symbol.replace("=", "%3D")
    quote = YAHOO_QUOTE.format(symbol=symbol)
    now = dt.datetime.now(TZ)
    out = {}
    last_url = ""
    y = start_year
    while y <= now.year:
        p1 = int(dt.datetime(y, 1, 1, tzinfo=TZ).timestamp())
        y_end = min(y + 4, now.year)
        p2 = int(dt.datetime(y_end, 12, 31, 23, 59, 59, tzinfo=TZ).timestamp())
        if y_end >= now.year:
            p2 = int(now.timestamp())
        url = YAHOO_CHART_PERIOD.format(symbol=sym, period1=p1, period2=p2)
        last_url = url
        r = subprocess.run(
            ["curl", "-sL", "-m", "120", "-A", "Mozilla/5.0", url],
            capture_output=True,
            text=True,
        )
        _parse_yahoo_chart(r.stdout, out)
        y += 5
    return out, quote, last_url


def fetch_riksbank_policy():
    """Riksbank SWEA policy rate (SECBREPOEFF)."""
    end = dt.datetime.now(TZ).date().isoformat()
    start = "1994-06-01"
    api = RIKSBANK_API.format(start=start, end=end)
    with urllib.request.urlopen(api, timeout=120) as r:
        obs = json.loads(r.read().decode())
    data = {o["date"]: float(o["value"]) for o in obs}
    return data, RIKSBANK_PAGE, api


def load_shiller_table():
    try:
        import xlrd
    except ImportError:
        raise RuntimeError("xlrd required for Shiller data")
    xls = os.path.join(
        os.environ.get("OP_DATA_DIR", os.path.expanduser("~/.cache/open-portfolio-data")),
        "valuation",
        "shiller_ie_data.xls",
    )
    os.makedirs(os.path.dirname(xls), exist_ok=True)
    if not os.path.exists(xls) or os.path.getsize(xls) < 1000:
        subprocess.run(["curl", "-sL", "-m", "120", "-A", "Mozilla/5.0", SHILLER_URL, "-o", xls], check=True)
    b = xlrd.open_workbook(xls)
    return xlrd, b.sheet_by_name("Data"), SHILLER_PAGE, SHILLER_URL


def load_shiller_cape():
    _, s, page_url, dl_url = load_shiller_table()
    series = []
    for r in range(8, s.nrows):
        d = s.cell_value(r, 0)
        cape = s.cell_value(r, 12)
        if not isinstance(d, float) or not isinstance(cape, float):
            continue
        yr = int(d)
        mo = round((d - yr) * 100)
        series.append((f"{yr}-{mo:02d}", float(cape)))
    return dict(series), page_url, dl_url


def load_shiller_trailing_pe():
    """Trailing 12-month P/E on S&P Composite: price ÷ trailing earnings (Shiller ie_data.xls: cols B÷D)."""
    _, s, page_url, dl_url = load_shiller_table()
    pe = {}
    for r in range(8, s.nrows):
        d = s.cell_value(r, 0)
        price = s.cell_value(r, 1)
        earn = s.cell_value(r, 3)
        if not isinstance(d, float) or not isinstance(price, float) or not isinstance(earn, float) or earn <= 0:
            continue
        yr = int(d)
        mo = round((d - yr) * 100)
        pe[f"{yr}-{mo:02d}"] = float(price) / float(earn)
    return pe, page_url, dl_url


def sorted_series(d):
    return sorted((k, v) for k, v in d.items())


def series_date_bounds(series):
    if not series:
        return None, None
    return series[0][0], series[-1][0]


def attach_context(box, hist, value, *, floor="1990-01", short_note=None):
    pct, since_year = percentile_in_history(hist, value, floor)
    box["percentile_since_1990"] = round(pct, 1) if pct is not None else None
    box["history_since"] = since_year
    box["context_line"] = pct_label(pct, since_year, short_note)
    box["state"] = state_band(pct)
    return box


def prov_meta(provider, series_id, source_url, download_url, series):
    first, last = series_date_bounds(series)
    return dict(
        provider=provider,
        series_id=series_id,
        source_url=source_url,
        download_url=download_url,
        fetched_at=_BUILD_FETCHED_AT,
        first_observation=first,
        last_observation=last,
    )


def sparkline(history, as_of, years=10, max_pts=80):
    cutoff = (parse_obs_date(as_of) - dt.timedelta(days=365 * years)).isoformat()
    pts = [(d, v) for d, v in history if d >= cutoff[:7] or d >= cutoff]
    pts = [(d, v) for d, v in pts if d <= as_of]
    if len(pts) > max_pts:
        step = max(1, len(pts) // max_pts)
        pts = pts[::step]
        if pts[-1][0] != history[-1][0]:
            pts.append(history[-1])
    return [{"date": d, "value": round(v, 4)} for d, v in pts]


def build_fred_box(spec, fetch=True):
    try:
        data, page_url, dl_url = fetch_fred(spec["fred_id"])
    except Exception as e:
        return None, str(e)
    series = sorted_series(data)
    if not series:
        return None, "empty series"
    as_of, value = series[-1]
    hist = series
    ch_kind = spec.get("change_unit", "level")
    if ch_kind == "level" and "pp" in (spec.get("suffix") or ""):
        ch_kind = "pp"
    if ch_kind == "level" and (spec.get("suffix") or "").strip() == "%":
        ch_kind = "pp"

    if spec.get("monthly_calendar"):
        monthly = [(month_key(d), v) for d, v in hist]
        ch_m, ch_y, _ = changes_on_monthly_series(monthly, month_key(as_of))
    elif ch_kind == "pct":
        end = parse_obs_date(as_of)
        _, v0 = value_on_or_before(hist, end)
        _, v1 = value_on_or_before(hist, calendar_offset(end, months=-1))
        _, v12 = value_on_or_before(hist, calendar_offset(end, years=-1))
        ch_m = 100 * (v0 / v1 - 1) if v1 else None
        ch_y = 100 * (v0 / v12 - 1) if v12 else None
    else:
        ch_m, ch_y = changes_on_daily_series(hist, as_of)

    ch_unit = ch_kind if ch_kind != "level" else "level"

    if spec.get("display_scale"):
        value = value * spec["display_scale"]
        ch_m = ch_m * spec["display_scale"] if ch_m is not None else None
        ch_y = ch_y * spec["display_scale"] if ch_y is not None else None

    box = dict(
        id=spec["id"],
        category=spec["category"],
        name=spec["name"],
        value=round(value, spec.get("round", 2)),
        value_display=f"{value:.{spec.get('round', 2)}f}{spec.get('suffix', '')}",
        unit=spec.get("unit", ""),
        as_of=as_of,
        source_provider="FRED",
        source_name=f"FRED {spec['fred_id']}",
        source_url=page_url,
        series_id=spec["fred_id"],
        change_1m=ch_m,
        change_1y=ch_y,
        sparkline=sparkline(hist, as_of, years=spec.get("spark_years", 10)),
        change_frequency=spec.get("change_frequency"),
        feeds_rules=spec.get("feeds_rules", False),
        rulebook_href=spec.get("rulebook_href"),
        info_only=not spec.get("feeds_rules", False),
        explanation=spec["explanation"],
        _provenance=prov_meta("FRED", spec["fred_id"], page_url, dl_url, hist),
        _hist_for_windows=hist,
    )
    if spec.get("frequency_label"):
        box["frequency_label"] = spec["frequency_label"]
    elif not spec.get("monthly_calendar") and not spec.get("change_frequency"):
        box["frequency_label"] = "Daily"
    attach_changes_for_box(
        box,
        hist,
        as_of,
        unit=ch_unit,
        monthly_calendar=spec.get("monthly_calendar", False),
    )
    attach_context(box, hist, value, floor=spec.get("pct_start", "1990-01")[:7], short_note=spec.get("history_note"))
    if spec.get("state_override"):
        box["state"] = spec["state_override"](value, box["percentile_since_1990"])
    if spec["id"] == "jobless_claims":
        for key in ("change_1m_label", "change_1y_label"):
            lab = box.get(key)
            if lab and ": " in lab:
                prefix, rest = lab.split(": ", 1)
                try:
                    num = float(rest.replace(",", "").split()[0])
                    tail = rest.split(None, 1)[1] if len(rest.split()) > 1 else ""
                    box[key] = f"{prefix}: {num:,.0f}" + (f" {tail}" if tail else "")
                except ValueError:
                    pass
    return box, None


def build_cape(fetch=True, rulebook_path=None):
    try:
        data, page_url, dl_url = load_shiller_cape()
    except Exception as e:
        return None, str(e)
    hist = sorted_series(data)
    monthly = [(month_key(d), v) for d, v in hist]
    as_of, value = hist[-1]
    ch_m, ch_y, _ = changes_on_monthly_series(monthly, month_key(as_of))
    box = dict(
        id="cape",
        category="valuation",
        name="Shiller CAPE (US)",
        value=round(value, 2),
        value_display=f"{value:.2f}",
        unit="ratio",
        as_of=as_of,
        source_provider="Shiller",
        source_name="Robert Shiller (shillerdata.com)",
        source_url=page_url,
        series_id="Shiller ie_data.xls col CAPE",
        change_1m=ch_m,
        change_1y=ch_y,
        change_1m_label=format_change("1 mo", ch_m, unit="pts"),
        change_1y_label=format_change("1 yr", ch_y, unit="pts"),
        sparkline=sparkline(hist, as_of, years=10),
        feeds_rules=True,
        rulebook_href=rulebook_path and href_for_subsection(rulebook_path, "invested-share dial"),
        info_only=False,
        explanation=(
            "CAPE compares the S&P 500 price to ten years of inflation-adjusted earnings — a slow, "
            "historical lens on how expensive US stocks look. Open Portfolio uses it in the valuation dial "
            "(rulebook §5). It can mislead for years if profits shift or if markets simply stay expensive."
        ),
        _provenance=prov_meta("Shiller", "CAPE", page_url, dl_url, hist),
        _hist_for_windows=hist,
    )
    attach_context(box, hist, value)
    return box, None


def build_trailing_pe(fetch=True):
    try:
        pe_d, page_url, dl_url = load_shiller_trailing_pe()
    except Exception as e:
        return None, str(e)
    hist = sorted_series(pe_d)
    as_of, value = hist[-1]
    monthly = [(month_key(d), v) for d, v in hist]
    ch_m, ch_y, _ = changes_on_monthly_series(monthly, month_key(as_of))
    box = dict(
        id="sp500_trailing_pe",
        category="valuation",
        name="Trailing 12-month P/E (S&P 500)",
        value=round(value, 2),
        value_display=f"{value:.2f}×",
        unit="ratio",
        as_of=as_of,
        frequency_label="Monthly",
        change_frequency="monthly",
        source_provider="Shiller",
        source_name="Shiller ie_data.xls (price ÷ earnings)",
        source_url=page_url,
        series_id="Shiller P/E",
        feeds_rules=False,
        info_only=True,
        explanation=(
            "S&P Composite price divided by trailing twelve-month real earnings — a faster-valuation lens than CAPE, "
            "but still based on reported earnings, not analyst forecasts."
        ),
        formula_note="Monthly: Shiller column P ÷ column E (S&P price index and trailing earnings).",
        _provenance=prov_meta("Shiller", "P/E", page_url, dl_url, hist),
        _hist_for_windows=hist,
    )
    apply_change_labels(box, ch_m=ch_m, ch_y=ch_y, unit="pts")
    attach_context(box, hist, value, floor="1990-01")
    return box, None


def build_cape_vs_real(fetch=True):
    try:
        cape_d, sh_page, sh_dl = load_shiller_cape()
        real_y, page_r, dl_r = fetch_fred("DFII10")
    except Exception as e:
        return None, str(e)
    cape_hist = sorted_series(cape_d)
    real_series = sorted_series(real_y)
    spread_hist = []
    for m, cv in cape_hist:
        if m >= "1990-01":
            ey_m = 100.0 / cv
            j = bisect.bisect_right([d for d, _ in real_series], m + "-31") - 1
            if j >= 0:
                spread_hist.append((m, ey_m - real_series[j][1]))
    if not spread_hist:
        return None, "no spread history"
    as_of_m, spread = spread_hist[-1]
    ch_m, ch_y, _ = changes_on_monthly_series(spread_hist, month_key(as_of_m))
    note = (
        "We do not show forward P/E: consistent free long-history forward estimates are not available. "
        "Forward P/E uses next-year expected earnings (noisy and revised often); CAPE uses ten years of real earnings."
    )
    box = dict(
        id="cape_earnings_yield_spread",
        category="valuation",
        name="CAPE earnings yield minus 10y real yield",
        value=round(spread, 2),
        value_display=f"{spread:.2f} pp",
        unit="percentage points",
        as_of=as_of_m,
        source_provider="Shiller + FRED",
        source_name="Shiller CAPE + FRED DFII10",
        source_url=page_r,
        source_links=[
            dict(label="Shiller CAPE", url=sh_page, provider="Shiller"),
            dict(label="FRED DFII10", url=page_r, provider="FRED"),
        ],
        series_id="DFII10 + Shiller CAPE",
        change_1m=ch_m,
        change_1y=ch_y,
        change_1m_label=format_change("1 mo", ch_m, unit="pp")
        if ch_m is not None
        else "1 mo: n/a (missing prior month in CAPE or TIPS series)",
        change_1y_label=format_change("1 yr", ch_y, unit="pp"),
        sparkline=sparkline(spread_hist, as_of_m, years=10),
        feeds_rules=False,
        info_only=True,
        explanation=(
            "Compares the earnings-yield implied by CAPE (roughly 1÷CAPE) to the inflation-linked US 10-year yield. "
            "When the spread is low or negative, bonds look competitive versus equities on this simple metric — but "
            "it ignores growth, taxes and timing, and is not a trading signal for Open Portfolio."
        ),
        valuation_note=note,
        _provenance=dict(
            cape=prov_meta("Shiller", "CAPE", sh_page, sh_dl, cape_hist),
            real_yield=prov_meta("FRED", "DFII10", page_r, dl_r, real_series),
            fetched_at=_BUILD_FETCHED_AT,
        ),
        _hist_for_windows=spread_hist,
    )
    attach_context(box, spread_hist, spread)
    return box, None


def build_price_asset(spec):
    try:
        if spec.get("fred_id"):
            data, page_url, dl_url = fetch_fred(spec["fred_id"])
            provider = "FRED"
        elif spec.get("yahoo_daily_chunked"):
            data, page_url, dl_url = fetch_yahoo_daily_chunked(
                spec["yahoo"], start_year=spec.get("yahoo_start_year", 2000)
            )
            provider = "Yahoo Finance"
        else:
            yrange = spec.get("yahoo_range", "max")
            data, page_url, dl_url = fetch_yahoo_daily(spec["yahoo"], range=yrange)
            provider = "Yahoo Finance"
    except Exception as e:
        return None, str(e)
    hist = sorted_series(data)
    as_of, value = hist[-1]
    peak = max(v for _, v in hist)
    dd = 100 * (1 - value / peak)
    end = parse_obs_date(as_of)
    _, v0 = value_on_or_before(hist, end)
    _, v1 = value_on_or_before(hist, calendar_offset(end, months=-1))
    _, v12 = value_on_or_before(hist, calendar_offset(end, years=-1))
    ch_m = 100 * (v0 / v1 - 1) if v1 else None
    ch_y = 100 * (v0 / v12 - 1) if v12 else None
    first_y = history_start_year(hist, "1990-01")
    years_span = int(as_of[:4]) - int(first_y)
    short_note = None
    if years_span < 15:
        short_note = f"only {years_span + 1} years of free history in this feed"
    box = dict(
        id=spec["id"],
        category=spec["category"],
        name=spec["name"],
        value=round(value, 2),
        value_display=f"${value:,.{spec.get('round', 0)}f}" if spec.get("usd") else f"{value:.2f}",
        unit=spec.get("unit", "USD"),
        as_of=as_of,
        source_provider=provider,
        source_name=spec.get("source_name") or (f"FRED {spec['fred_id']}" if spec.get("fred_id") else f"Yahoo Finance {spec['yahoo']}"),
        source_url=page_url,
        series_id=spec.get("fred_id") or spec["yahoo"],
        change_1m=ch_m,
        change_1y=ch_y,
        change_1m_label=format_change("1 mo", ch_m, unit="pct"),
        change_1y_label=format_change("1 yr", ch_y, unit="pct"),
        drawdown_from_high_pct=round(dd, 1),
        sparkline=sparkline(hist, as_of, years=min(10, years_span + 1)),
        feeds_rules=spec.get("feeds_rules", False),
        rulebook_href=spec.get("rulebook_href"),
        info_only=not spec.get("feeds_rules", False),
        explanation=spec["explanation"],
        _provenance=prov_meta(provider, spec.get("fred_id") or spec["yahoo"], page_url, dl_url, hist),
        _hist_for_windows=hist,
    )
    attach_context(box, hist, value, floor=first_y + "-01", short_note=short_note)
    ctx = box["context_line"]
    box["context_line"] = f"{ctx} · {dd:.1f}% below peak in this history window"
    return box, None


def build_monthly_inflation_yoy(box_id, name, fred_id, explanation):
    try:
        levels, page, dl = fetch_fred(fred_id)
    except Exception as e:
        return None, str(e)
    by_month = levels_by_calendar_month(sorted_series(levels))
    yoy = yoy_from_monthly_levels(by_month)
    if not yoy:
        return None, "insufficient history"
    as_of, value = yoy[-1]
    ch_m, ch_y, _ = changes_on_monthly_series(yoy, as_of)
    ch1_label = format_change("1 mo", ch_m, unit="pp")
    if ch_m is None:
        prev_yoy_m = add_months(as_of, -1)
        missing_level = add_months(prev_yoy_m, -12)
        if fred_id == "CPIAUCSL" and missing_level not in by_month:
            mon = dt.date(int(prev_yoy_m[:4]), int(prev_yoy_m[5:7]), 1).strftime("%b %Y")
            base = dt.date(int(missing_level[:4]), int(missing_level[5:7]), 1).strftime("%b %Y")
            ch1_label = (
                f"1 mo: n/a (can't compute {prev_yoy_m} YoY — FRED has no {missing_level} CPI level)"
            )
        else:
            ch1_label = f"1 mo: n/a (missing {add_months(as_of, -1)} YoY in published series)"
    box = dict(
        id=box_id,
        category="inflation",
        name=name,
        value=round(value, 2),
        value_display=f"{value:.2f}%",
        as_of=as_of,
        source_provider="FRED",
        source_name=f"FRED {fred_id}",
        source_url=page,
        series_id=fred_id,
        change_1m=ch_m,
        change_1y=ch_y,
        change_1m_label=ch1_label,
        change_1y_label=format_change("1 yr", ch_y, unit="pp"),
        sparkline=sparkline(yoy, as_of, years=10),
        feeds_rules=False,
        info_only=True,
        explanation=explanation,
        _provenance=prov_meta("FRED", fred_id, page, dl, yoy),
        _hist_for_windows=yoy,
    )
    attach_context(box, yoy, value)
    return box, None


def build_riksbank_policy():
    try:
        data, page, api = fetch_riksbank_policy()
    except Exception as e:
        return None, str(e)
    hist = sorted_series(data)
    as_of, value = hist[-1]
    ch_m, ch_y = changes_on_daily_series(hist, as_of)
    box = dict(
        id="riksbank_policy",
        category="rates",
        name="Riksbank policy rate",
        value=round(value, 2),
        value_display=f"{value:.2f}%",
        as_of=as_of,
        source_provider="Sveriges Riksbank",
        source_name="Riksbank SWEA (SECBREPOEFF)",
        source_url=page,
        series_id="SECBREPOEFF",
        change_1m=ch_m,
        change_1y=ch_y,
        change_1m_label=format_change("1 mo", ch_m, unit="pp"),
        change_1y_label=format_change("1 yr", ch_y, unit="pp"),
        sparkline=sparkline(hist, as_of, years=10),
        feeds_rules=False,
        info_only=True,
        explanation=(
            "Sweden’s policy rate (SWEA SECBREPOEFF). It changes at Riksbank monetary-policy meetings, "
            "not from day-to-day market quotes between meetings. Context for SEK; not an Open Portfolio trading input."
        ),
        _provenance=prov_meta("Sveriges Riksbank", "SECBREPOEFF", page, api, hist),
        _hist_for_windows=hist,
    )
    attach_context(box, hist, value, floor="1994-06")
    return box, None


def finalize_indicator_windows(box):
    hist = box.pop("_hist_for_windows", None)
    if hist is not None:
        attach_indicator_windows(
            box, hist, box["value"], box["as_of"], vs_avg_unit=vs_avg_unit_for_box(box)
        )
    return box


def build_all(fetch=True, portfolio_dir=None):
    global _BUILD_FETCHED_AT
    _BUILD_FETCHED_AT = utc_now()
    portfolio_dir = portfolio_dir or os.path.join(HERE, "..", "portfolios", "open-portfolio")

    class Ctx:
        pass

    ctx = Ctx()
    ctx.fetch = fetch
    ctx.portfolio_dir = portfolio_dir
    ctx.generated_at = _BUILD_FETCHED_AT
    ctx.fetch_fred = fetch_fred
    ctx.sorted_series = sorted_series
    ctx.attach_context = attach_context
    ctx.prov_meta = prov_meta
    ctx.sparkline = sparkline
    ctx.build_cape = build_cape
    ctx.build_trailing_pe = build_trailing_pe
    ctx.build_cape_vs_real = build_cape_vs_real
    ctx.build_fred_box = build_fred_box
    ctx.build_monthly_inflation_yoy = build_monthly_inflation_yoy
    ctx.build_price_asset = build_price_asset
    ctx.build_riksbank_policy = build_riksbank_policy
    ctx.fetch_yahoo_daily_chunked = fetch_yahoo_daily_chunked
    ctx.href_for_subsection = href_for_subsection
    ctx.RIKSBANK_PAGE = RIKSBANK_PAGE
    return run_build_all(ctx)


def merge_content(data, cfg_dir):
    import yaml

    path = os.path.join(cfg_dir, "indicators_content.yaml")
    if not os.path.exists(path):
        return data
    copy = yaml.safe_load(open(path)) or {}
    extra_path = os.path.join(cfg_dir, "indicators_content_ai.yaml")
    if os.path.exists(extra_path):
        copy.update(yaml.safe_load(open(extra_path)) or {})
    for box in data["indicators"]:
        cid = box["id"]
        meta = copy.get(cid, {})
        box["tagline"] = meta.get("tagline") or box.get("name", "")
        rm = dict(meta.get("read_more") or {})
        if meta.get("forward_pe_note"):
            rm["forward_pe_note"] = meta["forward_pe_note"]
        if not rm.get("measure"):
            rm["measure"] = box.get("formula_note") or box.get("explanation") or f"Source: {box.get('source_name', '')}."
        rm.setdefault("how_to_read", "Use the period switch to see whether today's reading is high or low versus recent years versus longer history.")
        rm.setdefault("limits", "Macro series are revised, unevenly sampled, and never sufficient on their own for trading decisions.")
        rm.setdefault("portfolio", "For information only — does not trigger trades in Open Portfolio v2.2.")
        if not rm.get("history"):
            rm["history"] = rm.get("measure", "")
        box["read_more"] = rm
        box["read_more_href"] = f"/indicators/{cid}/"
    return data


def write_site_json(fetch=True, out_path=None, portfolio_dir=None):
    out_path = out_path or os.path.join(HERE, "..", "site", "public", "data", "indicators.json")
    portfolio_dir = portfolio_dir or os.path.join(HERE, "..", "portfolios", "open-portfolio")
    data = build_all(fetch=fetch, portfolio_dir=portfolio_dir)
    series_prov = data.pop("_provenance", {})
    existing_next = {}
    existing_outlook = {}
    if os.path.exists(out_path):
        try:
            pinned = json.load(open(out_path))
            existing_next = pinned.get("next_12_months")
            existing_outlook = pinned.get("outlook")
        except Exception:
            existing_next = {}
            existing_outlook = {}
    fg_err = None
    if fetch:
        fg, fg_prov, fg_err = build_fear_greed(
            fetch_fred, fetch_yahoo_daily_chunked, sorted_series, prov_meta, data["generated_at"]
        )
        if fg:
            data["fear_greed"] = fg
            series_prov["fear_greed"] = fg_prov
        if os.environ.get("OP_REGENERATE_NEXT_12_MONTHS") == "1":
            fg_monthly = (fg or {}).get("monthly_scores") if fg else None
            fg_today = int(fg["composite"]) if fg and fg.get("composite") is not None else None
            n12, n12_prov, n12_err = build_next_12_months(
                fetch_fred,
                fetch_yahoo_daily_chunked,
                sorted_series,
                load_shiller_cape,
                fg_monthly,
                prov_meta,
                data["generated_at"],
                fear_greed_composite_today=fg_today,
            )
            if n12:
                data["next_12_months"] = n12
                series_prov["next_12_months"] = n12_prov
            elif n12_err:
                data.setdefault("skipped", []).append({"id": "next-12-months", "reason": n12_err})
        elif existing_next:
            data["next_12_months"] = existing_next
    data = merge_content(data, portfolio_dir)
    if fetch and os.environ.get("OP_REGENERATE_OUTLOOK") == "1":
        data["outlook"] = build_outlook(data)
    elif existing_outlook:
        data["outlook"] = existing_outlook
    if fg_err:
        data.setdefault("skipped", []).append({"id": "fear-greed", "reason": fg_err})
    data_dir = os.path.dirname(out_path)
    sizes = export_indicator_payload(data, data_dir)
    print("indicators.json bytes:", sizes["summary_bytes"], "sparklines bytes:", sizes["sparkline_bytes"])
    prov_path = os.path.join(portfolio_dir, "data", "indicators_provenance.json")
    json.dump(
        dict(
            generated_at=data["generated_at"],
            indicator_count=len(data["indicators"]),
            skipped=data["skipped"],
            series=series_prov,
        ),
        open(prov_path, "w"),
        indent=2,
    )
    return data


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true", default=True)
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args()
    d = write_site_json(fetch=not a.no_fetch)
    print("wrote", len(d["indicators"]), "indicators;", len(d["skipped"]), "skipped")