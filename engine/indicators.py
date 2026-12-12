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
from indicator_windows import attach_indicator_windows, vs_avg_unit_for_box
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


def load_shiller_cape():
    try:
        import xlrd
    except ImportError:
        raise RuntimeError("xlrd required for Shiller CAPE")
    xls = os.path.join(
        os.environ.get("OP_DATA_DIR", os.path.expanduser("~/.cache/open-portfolio-data")),
        "valuation",
        "shiller_ie_data.xls",
    )
    os.makedirs(os.path.dirname(xls), exist_ok=True)
    if not os.path.exists(xls) or os.path.getsize(xls) < 1000:
        subprocess.run(["curl", "-sL", "-m", "120", "-A", "Mozilla/5.0", SHILLER_URL, "-o", xls], check=True)
    b = xlrd.open_workbook(xls)
    s = b.sheet_by_name("Data")
    series = []
    for r in range(8, s.nrows):
        d = s.cell_value(r, 0)
        cape = s.cell_value(r, 12)
        if not isinstance(d, float) or not isinstance(cape, float):
            continue
        yr = int(d)
        mo = round((d - yr) * 100)
        series.append((f"{yr}-{mo:02d}", float(cape)))
    return dict(series), SHILLER_PAGE, SHILLER_URL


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
        change_1m_label=format_change("1 mo", ch_m, unit=ch_kind if ch_kind != "level" else "level"),
        change_1y_label=format_change("1 yr", ch_y, unit=ch_kind if ch_kind != "level" else "level"),
        sparkline=sparkline(hist, as_of, years=spec.get("spark_years", 10)),
        feeds_rules=spec.get("feeds_rules", False),
        rulebook_href=spec.get("rulebook_href"),
        info_only=not spec.get("feeds_rules", False),
        explanation=spec["explanation"],
        _provenance=prov_meta("FRED", spec["fred_id"], page_url, dl_url, hist),
        _hist_for_windows=hist,
    )
    attach_context(box, hist, value, floor=spec.get("pct_start", "1990-01")[:7], short_note=spec.get("history_note"))
    if spec.get("state_override"):
        box["state"] = spec["state_override"](value, box["percentile_since_1990"])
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
                f"1 mo: n/a (can't compute {mon} YoY — FRED has no {base} CPI level)"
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
        explanation="Sweden’s main policy interest rate (SWEA series SECBREPOEFF). Context for SEK and Nordic rates; not an Open Portfolio trading input.",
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
    skipped = []
    boxes = []
    extras = []
    portfolio_dir = portfolio_dir or os.path.join(HERE, "..", "portfolios", "open-portfolio")
    rb_path = os.path.join(portfolio_dir, "rulebook.md")
    fear_href = href_for_subsection(rb_path, "fear tranche")

    box, err = build_cape(fetch, rulebook_path=rb_path)
    if box:
        boxes.append(box)
    else:
        skipped.append({"id": "cape", "reason": err})

    b, err = build_cape_vs_real(fetch)
    if b:
        boxes.append(b)
        extras.append(b.pop("valuation_note", None))
    else:
        skipped.append({"id": "cape_earnings_yield_spread", "reason": err})

    fred_specs = [
        dict(
            id="vix",
            category="fear",
            name="VIX (volatility index)",
            fred_id="VIXCLS",
            suffix="",
            change_unit="pts",
            feeds_rules=True,
            rulebook_href=fear_href,
            explanation=(
                "Cboe’s measure of expected near-term US stock volatility. Open Portfolio’s fear tranche (rulebook §4a) can add equity "
                "exposure when the VIX is very high. Spikes often coincide with panic, but a high VIX does not mean the bottom is in."
            ),
        ),
        dict(id="wti_oil", category="oil", name="WTI crude oil", fred_id="DCOILWTICO", suffix=" USD/bbl", change_unit="pct", explanation="US benchmark crude price. Feeds transport and inflation expectations; moves with geopolitics and can diverge from stocks for long stretches."),
        dict(id="brent_oil", category="oil", name="Brent crude oil", fred_id="DCOILBRENTEU", suffix=" USD/bbl", change_unit="pct", explanation="International crude benchmark. Similar drivers to WTI; useful context for Europe-linked inflation and energy shocks."),
        dict(id="us10y", category="rates", name="US 10-year Treasury yield", fred_id="DGS10", suffix="%", change_unit="pp", explanation="Benchmark long US government borrowing rate. When it rises quickly, growth stocks often wobble — but the relationship is not one-to-one."),
        dict(
            id="fed_funds",
            category="rates",
            name="US effective federal funds rate",
            fred_id="DFF",
            suffix="%",
            change_unit="pp",
            explanation="The effective federal funds rate is the market rate on overnight loans; the Federal Reserve keeps it near its target range.",
        ),
        dict(id="ecb_deposit", category="rates", name="ECB deposit facility rate", fred_id="ECBDFR", suffix="%", change_unit="pp", explanation="Key euro-area policy rate. Matters for European assets and EUR cash returns; Open Portfolio does not trade on it directly."),
        dict(id="baa_spread", category="credit", name="Moody's Baa corporate vs 10y Treasury", fred_id="BAA10Y", suffix="%", change_unit="pp", explanation="Extra yield on riskier corporate bonds over Treasuries. Wider spreads signal credit stress; can rise before or during recessions without timing the market."),
        dict(id="yield_curve", category="rates", name="10y minus 2y Treasury spread", fred_id="T10Y2Y", suffix=" pp", change_unit="pp", state_override=lambda v, p: "high" if v < 0 else state_band(p), explanation="When negative, the curve is inverted: long rates below short rates. Inversions have often preceded recessions, but with long and variable lags — context only, not a trigger."),
        dict(id="dxy", category="fx", name="Broad US dollar index", fred_id="DTWEXBGS", suffix="", change_unit="pts", explanation="Trade-weighted dollar strength. A stronger dollar can hurt US exporters and tighten global conditions; link to your portfolio is indirect."),
        dict(id="us_unemployment", category="labour", name="US unemployment rate", fred_id="UNRATE", suffix="%", change_unit="pp", monthly_calendar=True, explanation="Share of the labour force without work. Rises lag recessions; low unemployment can coincide with late-cycle euphoria. Lagging, not predictive by itself."),
        dict(
            id="sahm",
            category="labour",
            name="Sahm rule indicator",
            fred_id="SAHMREALTIME",
            suffix=" pp",
            change_unit="pp",
            monthly_calendar=True,
            explanation="Claudia Sahm’s real-time indicator based on unemployment. It is designed to flag when the three-month average unemployment rate has risen 0.5 percentage points above its prior 12-month low — context for recessions, not an Open Portfolio rule.",
        ),
        dict(id="stress_fsi", category="credit", name="St. Louis Fed financial stress index", fred_id="STLFSI4", suffix="", change_unit="pts", explanation="Combines several market stress measures. High readings mean strained conditions; still not a buy/sell signal for this site."),
    ]
    for spec in fred_specs:
        box, err = build_fred_box(spec, fetch)
        if box:
            boxes.append(box)
        else:
            skipped.append({"id": spec["id"], "reason": err})

    b, err = build_monthly_inflation_yoy(
        "us_cpi_yoy",
        "US CPI inflation (year on year)",
        "CPIAUCSL",
        "How fast US consumer prices rose over the past twelve months. High inflation erodes cash and can push central banks to raise rates, which affects bonds and stocks — but the link to short-term returns is messy and not a trading input here.",
    )
    if b:
        boxes.append(b)
    else:
        skipped.append({"id": "us_cpi_yoy", "reason": err})

    b, err = build_monthly_inflation_yoy(
        "ea_hicp_yoy",
        "Euro area HICP inflation (year on year)",
        "CP0000EZ19M086NEST",
        "Euro-area consumer inflation. Parallel to US CPI for European context; does not drive Open Portfolio rules.",
    )
    if b:
        boxes.append(b)
    else:
        skipped.append({"id": "ea_hicp_yoy", "reason": err})

    for asset in (
        dict(id="bitcoin", name="Bitcoin (USD)", fred_id="CBBTCUSD", category="crypto", usd=True, round=0, explanation="Digital asset price in USD. Highly volatile; not part of Open Portfolio’s VIX/CAPE rules on this page."),
        dict(id="gold", name="Gold futures (USD)", yahoo="GC=F", category="commodities", source_name="Yahoo Finance GC=F", usd=True, round=0, yahoo_daily_chunked=True, yahoo_start_year=2000, explanation="Gold priced in USD via COMEX futures. Often discussed in crises; can rise or fall when stocks fall."),
    ):
        box, err = build_price_asset(asset)
        if box:
            boxes.append(box)
        else:
            if asset["id"] == "bitcoin" and err:
                box, err2 = build_price_asset({**asset, "fred_id": None, "yahoo": "BTC-USD", "source_name": "Yahoo Finance BTC-USD"})
                if box:
                    boxes.append(box)
                else:
                    skipped.append({"id": "bitcoin", "reason": err2 or err})
            else:
                skipped.append({"id": asset["id"], "reason": err})

    b, err = build_riksbank_policy()
    if b:
        boxes.append(b)
    else:
        skipped.append({"id": "riksbank_policy", "reason": err})

    provenance = {}
    for box in boxes:
        finalize_indicator_windows(box)
        prov = box.pop("_provenance", None)
        if prov:
            provenance[box["id"]] = prov

    out = dict(
        generated_at=_BUILD_FETCHED_AT,
        label="Macro context only — not investment advice. Only VIX and Shiller CAPE feed Open Portfolio rules (v2.2).",
        window_comparison_note=(
            "Short windows show whether something is high or low compared with recent years; long windows show it "
            "against history. They can disagree. Example: CAPE vs 5-yr average vs full history since 1871."
        ),
        valuation_note=extras[0] if extras else None,
        indicators=boxes,
        skipped=skipped,
        state_legend=dict(
            low="Below ~33rd percentile vs this series’ history",
            typical="Middle third",
            high="Above ~67th percentile vs this series’ history",
        ),
        _provenance=provenance,
    )
    return out


def merge_content(data, cfg_dir):
    import yaml

    path = os.path.join(cfg_dir, "indicators_content.yaml")
    if not os.path.exists(path):
        return data
    copy = yaml.safe_load(open(path)) or {}
    for box in data["indicators"]:
        cid = box["id"]
        if cid not in copy:
            continue
        meta = copy[cid]
        box["tagline"] = meta.get("tagline", "")
        box["read_more"] = meta.get("read_more", {})
        box["read_more_href"] = f"/indicators/#{cid}"
    return data


def write_site_json(fetch=True, out_path=None, portfolio_dir=None):
    out_path = out_path or os.path.join(HERE, "..", "site", "public", "data", "indicators.json")
    portfolio_dir = portfolio_dir or os.path.join(HERE, "..", "portfolios", "open-portfolio")
    data = build_all(fetch=fetch, portfolio_dir=portfolio_dir)
    series_prov = data.pop("_provenance", {})
    data = merge_content(data, portfolio_dir)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(data, open(out_path, "w"), indent=1)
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