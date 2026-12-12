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
YAHOO_CHART = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=10y&interval=1d"


def utc_now():
    return dt.datetime.now(TZ).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch_fred(series_id):
    url = FRED_CSV.format(series_id=series_id)
    with urllib.request.urlopen(url, timeout=120) as r:
        text = r.read().decode("utf-8", errors="replace")
    rows = list(csv.reader(io.StringIO(text)))
    out = {}
    for row in rows[1:]:
        if len(row) < 2 or row[1] in ("", "."):
            continue
        out[row[0]] = float(row[1])
    return out, url


def fetch_yahoo_daily(symbol):
    url = YAHOO_CHART.format(symbol=symbol.replace("=", "%3D"))
    r = subprocess.run(
        ["curl", "-sL", "-m", "90", "-A", "Mozilla/5.0", url],
        capture_output=True,
        text=True,
    )
    j = json.loads(r.stdout)["chart"]["result"][0]
    closes = j["indicators"]["quote"][0]["close"]
    ts = j["timestamp"]
    out = {}
    for t, c in zip(ts, closes):
        if c is not None:
            d = dt.datetime.fromtimestamp(t, TZ).strftime("%Y-%m-%d")
            out[d] = float(c)
    return out, url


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
    return dict(series), SHILLER_URL


def percentile_since_1990(history, value, start="1990-01-01"):
    cutoff = start[:7] if len(start) == 10 else start
    hist = [v for d, v in history if d >= cutoff and isinstance(v, (int, float))]
    if not hist:
        return None
    return 100.0 * sum(1 for v in hist if v <= value) / len(hist)


def state_band(pct):
    if pct is None:
        return "normal"
    if pct < 33:
        return "calm"
    if pct < 67:
        return "normal"
    return "stretched"


def pct_label(pct):
    if pct is None:
        return ""
    if pct >= 50:
        return f"higher than {pct:.0f}% of readings since 1990"
    return f"lower than {100 - pct:.0f}% of readings since 1990"


def sorted_series(d):
    return sorted((k, v) for k, v in d.items())


def parse_obs_date(d):
    if len(d) == 7:
        return dt.date(int(d[:4]), int(d[5:7]), 1)
    return dt.date.fromisoformat(d[:10])


def value_at_offset(series, as_of, days_back):
    keys = [k for k, _ in series]
    smap = dict(series)
    if as_of not in smap:
        j = bisect.bisect_right(keys, as_of) - 1
        if j < 0:
            return None
        as_of = keys[j]
    target = (parse_obs_date(as_of) - dt.timedelta(days=days_back)).isoformat()
    j = bisect.bisect_right(keys, target) - 1
    if j < 0:
        return None
    return series[j][1]


def value_months_back(series, as_of, months):
    keys = [k for k, _ in series]
    smap = dict(series)
    if as_of not in smap:
        j = bisect.bisect_right(keys, as_of) - 1
        if j < 0:
            return None
        as_of = keys[j]
    y, m = int(as_of[:4]), int(as_of[5:7])
    m -= months
    while m < 1:
        m += 12
        y -= 1
    target = f"{y}-{m:02d}"
    j = bisect.bisect_right(keys, target) - 1
    if j < 0:
        return None
    return series[j][1]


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
        data, url = fetch_fred(spec["fred_id"])
    except Exception as e:
        return None, str(e)
    series = sorted_series(data)
    if not series:
        return None, "empty series"
    as_of, value = series[-1]
    hist = series
    pct = percentile_since_1990(hist, value, spec.get("pct_start", "1990-01-01"))
    prev_m = value_at_offset(hist, as_of, 30)
    prev_y = value_at_offset(hist, as_of, 365)
    ch_m = round(value - prev_m, 4) if prev_m is not None else None
    ch_y = round(value - prev_y, 4) if prev_y is not None else None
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
        source_name=spec.get("source_name", "FRED"),
        source_url=url,
        series_id=spec["fred_id"],
        change_1m=ch_m,
        change_1y=ch_y,
        change_1m_label=(f"{ch_m:+.2f}{spec.get('change_suffix', '')}" if ch_m is not None else None),
        change_1y_label=(f"{ch_y:+.2f}{spec.get('change_suffix', '')}" if ch_y is not None else None),
        sparkline=sparkline(hist, as_of, years=spec.get("spark_years", 10)),
        percentile_since_1990=round(pct, 1) if pct is not None else None,
        context_line=pct_label(pct),
        state=spec.get("state_override")(value, pct) if spec.get("state_override") else state_band(pct),
        feeds_rules=spec.get("feeds_rules", False),
        rulebook_href=spec.get("rulebook_href"),
        info_only=not spec.get("feeds_rules", False),
        explanation=spec["explanation"],
    )
    return box, None


def build_cape(fetch=True):
    try:
        data, url = load_shiller_cape()
    except Exception as e:
        return None, str(e)
    hist = sorted_series(data)
    as_of, value = hist[-1]
    pct = percentile_since_1990(hist, value)
    prev_m = value_months_back(hist, as_of, 1) if len(as_of) == 7 else value_at_offset(hist, as_of, 30)
    prev_y = value_months_back(hist, as_of, 12) if len(as_of) == 7 else value_at_offset(hist, as_of, 365)
    box = dict(
        id="cape",
        category="valuation",
        name="Shiller CAPE (US)",
        value=round(value, 2),
        value_display=f"{value:.2f}",
        unit="ratio",
        as_of=as_of,
        source_name="Robert Shiller (shillerdata.com)",
        source_url=url,
        series_id="Shiller ie_data.xls col CAPE",
        change_1m=round(value - prev_m, 2) if prev_m else None,
        change_1y=round(value - prev_y, 2) if prev_y else None,
        change_1m_label=f"{value - prev_m:+.2f}" if prev_m else None,
        change_1y_label=f"{value - prev_y:+.2f}" if prev_y else None,
        sparkline=sparkline(hist, as_of, years=10),
        percentile_since_1990=round(pct, 1),
        context_line=pct_label(pct),
        state=state_band(pct),
        feeds_rules=True,
        rulebook_href="/rulebook#5-valuation-dial-and-invested-share",
        info_only=False,
        explanation=(
            "CAPE compares the S&P 500 price to ten years of inflation-adjusted earnings — a slow, "
            "historical lens on how expensive US stocks look. Open Portfolio uses it in the valuation dial "
            "(rulebook §5). It can mislead for years if profits shift or if markets simply stay expensive."
        ),
    )
    return box, None


def build_cape_vs_real(fetch=True):
    try:
        cape_d, _ = load_shiller_cape()
        real_y, url_r = fetch_fred("DFII10")
    except Exception as e:
        return None, str(e)
    cape_hist = sorted_series(cape_d)
    as_of_m, cape = cape_hist[-1]
    ey = 100.0 / cape
    real_series = sorted_series(real_y)
    as_of, real = real_series[-1]
    spread = ey - real
    # history: align monthly cape earnings yield with monthly avg real yield
    spread_hist = []
    for m, cv in cape_hist:
        if m >= "1990-01":
            ey_m = 100.0 / cv
            rd = [v for d, v in real_series if d.startswith(m[:7]) or d <= m + "-31"]
            if not rd:
                j = bisect.bisect_right([d for d, _ in real_series], m + "-28") - 1
                if j >= 0:
                    rd = [real_series[j][1]]
            if rd:
                spread_hist.append((m, ey_m - rd[-1]))
    pct = percentile_since_1990(spread_hist, spread)
    prev_y_sp = value_at_offset(spread_hist, as_of_m, 365)
    return (
    dict(
        id="cape_earnings_yield_spread",
        category="valuation",
        name="CAPE earnings yield minus 10y real yield",
        value=round(spread, 2),
        value_display=f"{spread:.2f} pp",
        unit="percentage points",
        as_of=as_of,
        source_name="Shiller CAPE + FRED DFII10",
        source_url=url_r,
        series_id="DFII10 + Shiller",
        change_1m=None,
        change_1y=round(spread - prev_y_sp, 2) if prev_y_sp is not None else None,
        change_1m_label=None,
        change_1y_label=f"{spread - prev_y_sp:+.2f} pp" if prev_y_sp is not None else None,
        sparkline=sparkline(spread_hist, as_of_m, years=10),
        percentile_since_1990=round(pct, 1) if pct else None,
        context_line=pct_label(pct),
        state=state_band(pct),
        feeds_rules=False,
        info_only=True,
        explanation=(
            "Compares the earnings-yield implied by CAPE (roughly 1÷CAPE) to the inflation-linked US 10-year yield. "
            "When the spread is low or negative, bonds look competitive versus equities on this simple metric — but "
            "it ignores growth, taxes and timing, and is not a trading signal for Open Portfolio."
        ),
        valuation_note=(
            "We do not show forward P/E: consistent free long-history forward estimates are not available. "
            "Forward P/E uses next-year expected earnings (noisy and revised often); CAPE uses ten years of real earnings."
        ),
    ),
    None,
    )


def build_price_asset(spec):
    try:
        if spec.get("fred_id"):
            data, url = fetch_fred(spec["fred_id"])
        else:
            data, url = fetch_yahoo_daily(spec["yahoo"])
    except Exception as e:
        return None, str(e)
    hist = sorted_series(data)
    as_of, value = hist[-1]
    peak = max(v for _, v in hist)
    dd = 100 * (1 - value / peak)
    pct = percentile_since_1990(hist, value)
    prev_m = value_at_offset(hist, as_of, 30)
    prev_y = value_at_offset(hist, as_of, 365)
    ch_m = 100 * (value / prev_m - 1) if prev_m else None
    ch_y = 100 * (value / prev_y - 1) if prev_y else None
    return dict(
        id=spec["id"],
        category=spec["category"],
        name=spec["name"],
        value=round(value, 2),
        value_display=f"${value:,.{spec.get('round', 0)}f}" if spec.get("usd") else f"{value:.2f}",
        unit=spec.get("unit", "USD"),
        as_of=as_of,
        source_name=spec.get("source_name", "FRED"),
        source_url=url,
        series_id=spec.get("fred_id") or spec["yahoo"],
        change_1m_label=f"{ch_m:+.1f}% vs ~1m" if ch_m is not None else None,
        change_1y_label=f"{ch_y:+.1f}% vs ~1y" if ch_y is not None else None,
        drawdown_from_high_pct=round(dd, 1),
        context_line=f"{pct_label(pct)} · {dd:.1f}% below all-time high in this window",
        sparkline=sparkline(hist, as_of, years=10),
        percentile_since_1990=round(pct, 1) if pct else None,
        state=state_band(pct),
        feeds_rules=spec.get("feeds_rules", False),
        rulebook_href=spec.get("rulebook_href"),
        info_only=not spec.get("feeds_rules", False),
        explanation=spec["explanation"],
    ), None


def build_cpi_yoy():
    try:
        cpi, url = fetch_fred("CPIAUCSL")
    except Exception as e:
        return None, str(e)
    series = sorted_series(cpi)
    yoy = []
    for i, (d, v) in enumerate(series):
        if i < 12:
            continue
        prev = series[i - 12][1]
        yoy.append((d, 100 * (v / prev - 1)))
    if not yoy:
        return None, "insufficient CPI"
    as_of, value = yoy[-1]
    pct = percentile_since_1990(yoy, value)
    prev_m = value_at_offset(yoy, as_of, 30)
    prev_y = value_at_offset(yoy, as_of, 365)
    return dict(
        id="us_cpi_yoy",
        category="inflation",
        name="US CPI inflation (year on year)",
        value=round(value, 2),
        value_display=f"{value:.2f}%",
        as_of=as_of,
        source_name="FRED CPIAUCSL",
        source_url=url,
        series_id="CPIAUCSL",
        change_1m_label=f"{value - prev_m:+.2f} pp vs ~1m" if prev_m is not None else None,
        change_1y_label=f"{value - prev_y:+.2f} pp vs ~1y" if prev_y is not None else None,
        sparkline=sparkline(yoy, as_of, years=10),
        percentile_since_1990=round(pct, 1),
        context_line=pct_label(pct),
        state=state_band(pct),
        feeds_rules=False,
        info_only=True,
        explanation=(
            "How fast US consumer prices rose over the past twelve months. High inflation erodes cash and can push central banks "
            "to raise rates, which affects bonds and stocks — but the link to short-term returns is messy and not a trading input here."
        ),
    ), None


def build_all(fetch=True):
    skipped = []
    boxes = []
    extras = []

    for fn in (build_cape,):
        box, err = fn(fetch)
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
            change_suffix="",
            feeds_rules=True,
            rulebook_href="/rulebook#4a-vix-fear-tranche",
            explanation=(
                "Cboe’s measure of expected near-term US stock volatility. Open Portfolio’s fear tranche (rulebook §4a) can add equity "
                "exposure when the VIX is very high. Spikes often coincide with panic, but a high VIX does not mean the bottom is in."
            ),
        ),
        dict(id="wti_oil", category="oil", name="WTI crude oil", fred_id="DCOILWTICO", suffix=" USD/bbl", explanation="US benchmark crude price. Feeds transport and inflation expectations; moves with geopolitics and can diverge from stocks for long stretches."),
        dict(id="brent_oil", category="oil", name="Brent crude oil", fred_id="DCOILBRENTEU", suffix=" USD/bbl", explanation="International crude benchmark. Similar drivers to WTI; useful context for Europe-linked inflation and energy shocks."),
        dict(id="us10y", category="rates", name="US 10-year Treasury yield", fred_id="DGS10", suffix="%", explanation="Benchmark long US government borrowing rate. When it rises quickly, growth stocks often wobble — but the relationship is not one-to-one."),
        dict(id="fed_funds", category="rates", name="US Fed funds effective rate", fred_id="DFF", suffix="%", explanation="Short-term policy rate set by the Federal Reserve. It steers financial conditions; markets often move before or after the Fed, not with it."),
        dict(id="ecb_deposit", category="rates", name="ECB deposit facility rate", fred_id="ECBDFR", suffix="%", explanation="Key euro-area policy rate. Matters for European assets and EUR cash returns; Open Portfolio does not trade on it directly."),
        dict(id="baa_spread", category="credit", name="Moody's Baa corporate vs 10y Treasury", fred_id="BAA10Y", suffix="%", explanation="Extra yield on riskier corporate bonds over Treasuries. Wider spreads signal credit stress; can rise before or during recessions without timing the market."),
        dict(id="yield_curve", category="rates", name="10y minus 2y Treasury spread", fred_id="T10Y2Y", suffix=" pp", state_override=lambda v, p: "stretched" if v < 0 else state_band(p), explanation="When negative, the curve is inverted: long rates below short rates. Inversions have often preceded recessions, but with long and variable lags — context only, not a trigger."),
        dict(id="dxy", category="fx", name="Broad US dollar index", fred_id="DTWEXBGS", suffix="", explanation="Trade-weighted dollar strength. A stronger dollar can hurt US exporters and tighten global conditions; link to your portfolio is indirect."),
        dict(id="us_unemployment", category="labour", name="US unemployment rate", fred_id="UNRATE", suffix="%", explanation="Share of the labour force without work. Rises lag recessions; low unemployment can coincide with late-cycle euphoria. Lagging, not predictive by itself."),
        dict(id="sahm", category="labour", name="Sahm rule (recession signal)", fred_id="SAHMREALTIME", suffix=" pp", explanation="Realtime recession indicator based on unemployment momentum. Flagged when it crosses thresholds — useful context, not an Open Portfolio rule."),
        dict(id="stress_fsi", category="credit", name="St. Louis Fed financial stress index", fred_id="STLFSI4", suffix="", explanation="Combines several market stress measures. High readings mean strained conditions; still not a buy/sell signal for this site."),
    ]
    for spec in fred_specs:
        box, err = build_fred_box(spec, fetch)
        if box:
            boxes.append(box)
        else:
            skipped.append({"id": spec["id"], "reason": err})

    b, err = build_cpi_yoy()
    if b:
        boxes.append(b)
    else:
        skipped.append({"id": "us_cpi_yoy", "reason": err})

    # Euro HICP YoY - FPCPITOTLZGEMU annual - try CP0000EZ19M086NEST
    try:
        hicp, url = fetch_fred("CP0000EZ19M086NEST")
        series = sorted_series(hicp)
        yoy = []
        for i, (d, v) in enumerate(series):
            if i < 12:
                continue
            yoy.append((d, 100 * (v / series[i - 12][1] - 1)))
        as_of, value = yoy[-1]
        pct = percentile_since_1990(yoy, value)
        boxes.append(
            dict(
                id="ea_hicp_yoy",
                category="inflation",
                name="Euro area HICP inflation (year on year)",
                value=round(value, 2),
                value_display=f"{value:.2f}%",
                as_of=as_of,
                source_name="FRED CP0000EZ19M086NEST",
                source_url=url,
                series_id="CP0000EZ19M086NEST",
                change_1y_label=None,
                sparkline=sparkline(yoy, as_of, years=10),
                percentile_since_1990=round(pct, 1),
                context_line=pct_label(pct),
                state=state_band(pct),
                feeds_rules=False,
                info_only=True,
                explanation="Euro-area consumer inflation. Parallel to US CPI for European context; does not drive Open Portfolio rules.",
            )
        )
    except Exception as e:
        skipped.append({"id": "ea_hicp_yoy", "reason": str(e)})

    for asset in (
        dict(id="bitcoin", name="Bitcoin (USD)", fred_id="CBBTCUSD", category="crypto", usd=True, round=0, explanation="Digital asset price in USD. Highly volatile; not part of Open Portfolio’s VIX/CAPE rules on this page."),
        dict(id="gold", name="Gold futures (USD)", yahoo="GC=F", category="commodities", source_name="Yahoo Finance GC=F", usd=True, round=0, explanation="Gold priced in USD via COMEX futures. Often discussed in crises; can rise or fall when stocks fall."),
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

    # Riksbank — skip unless API works
    skipped.append({"id": "riksbank_policy", "reason": "Riksbank API not wired in this build; no free pinned series committed"})

    out = dict(
        generated_at=utc_now(),
        label="Macro context only — not investment advice. Only VIX and Shiller CAPE feed Open Portfolio rules (v2.2).",
        valuation_note=extras[0] if extras else None,
        indicators=boxes,
        skipped=skipped,
        state_legend=dict(calm="Below ~33rd percentile since 1990", normal="Middle third", stretched="Above ~67th percentile"),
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
    data = build_all(fetch=fetch)
    data = merge_content(data, portfolio_dir)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(data, open(out_path, "w"), indent=1)
    prov = os.path.join(HERE, "..", "portfolios", "open-portfolio", "data", "indicators_provenance.json")
    json.dump(
        dict(
            generated_at=data["generated_at"],
            indicator_count=len(data["indicators"]),
            skipped=data["skipped"],
            note="Computed dashboard stats only; raw full series remain in gitignored cache when fetched.",
        ),
        open(prov, "w"),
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