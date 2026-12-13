"""Build all indicator boxes and ordered output payload."""
import json
import os
import urllib.request

from indicator_builders_extra import (
    build_buffett,
    build_copper_gold_ratio,
    build_corporate_debt_gdp,
    build_levels_yoy_pct,
    build_yahoo_pair_ratio,
    build_yoy_monthly_levels,
    quarter_label,
    year_label,
)
from indicator_groups import HOME_STRIP_IDS, assemble_boxes, groups_meta
from indicator_math import (
    calendar_offset,
    changes_on_daily_series,
    changes_on_monthly_series,
    format_change,
    month_key,
    parse_obs_date,
    value_on_or_before,
    yoy_from_monthly_levels,
    levels_by_calendar_month,
    state_band,
)
from indicator_frequency import apply_change_labels, attach_changes_for_box, changes_on_quarterly_series
from indicator_windows import attach_indicator_windows, vs_avg_unit_for_box
from scb_fetch import fetch_scb_cpif_yoy_history


def yoy_percent_history(hist):
    out = []
    for d, v in hist:
        end = parse_obs_date(d)
        _, vy = value_on_or_before(hist, end)
        _, y1 = value_on_or_before(hist, calendar_offset(end, years=-1))
        if vy is not None and y1:
            out.append((d, 100.0 * (vy / y1 - 1.0)))
    return out


def pct_of_gdp_history(num_hist, gdp_hist, num_scale=1 / 1000.0):
    gmap = dict(gdp_hist)
    return [
        (d, 100.0 * (n * num_scale) / gmap[d])
        for d, n in num_hist
        if d in gmap and gmap[d]
    ]


def riksbank_observations(series_id, start="2000-01-01"):
    end = __import__("datetime").datetime.now(__import__("zoneinfo").ZoneInfo("UTC")).date().isoformat()
    api = f"https://api.riksbank.se/swea/v1/Observations/{series_id}/{start}/{end}"
    with urllib.request.urlopen(api, timeout=120) as r:
        obs = json.loads(r.read().decode())
    return {o["date"]: float(o["value"]) for o in obs}, api


def run_build_all(ctx):
    """ctx: object with fetch_fred, sorted_series, attach_context, prov_meta, sparkline, build_* functions."""
    skipped = []
    built = {}
    extras = []
    portfolio_dir = ctx.portfolio_dir
    rb_path = os.path.join(portfolio_dir, "rulebook.md")
    fear_href = ctx.href_for_subsection(rb_path, "fear tranche")

    def reg(box, err=None, iid=None):
        if box:
            built[box["id"]] = box
        elif err:
            skipped.append({"id": iid, "reason": err})

    def reg_pair(res, iid=None):
        if not res:
            skipped.append({"id": iid, "reason": "empty builder result"})
            return
        box, err = res
        reg(box, err, iid)

    reg_pair(ctx.build_cape(ctx.fetch, rulebook_path=rb_path))
    reg_pair(ctx.build_trailing_pe(ctx.fetch))
    r = ctx.build_cape_vs_real(ctx.fetch)
    if r[0]:
        extras.append(r[0].pop("valuation_note", None))
    reg_pair(r)

    if ctx.fetch:
        reg_pair(build_buffett(ctx.fetch_fred, ctx.sorted_series, ctx.attach_context, ctx.prov_meta))
        reg_pair(build_corporate_debt_gdp(ctx.fetch_fred, ctx.sorted_series, ctx.attach_context, ctx.prov_meta))
        reg_pair(
            build_copper_gold_ratio(
                ctx.fetch_fred, ctx.fetch_yahoo_daily_chunked, ctx.sorted_series, ctx.attach_context, ctx.prov_meta
            )
        )

    fred_specs = [
        dict(id="fed_funds", category="rates", name="US effective federal funds rate", fred_id="DFF", suffix="%", change_unit="pp", explanation="Overnight US policy rate."),
        dict(id="ecb_deposit", category="rates", name="ECB deposit facility rate", fred_id="ECBDFR", suffix="%", change_unit="pp", explanation="Euro-area policy rate."),
        dict(id="us10y", category="rates", name="US 10-year Treasury yield", fred_id="DGS10", suffix="%", change_unit="pp", explanation="Benchmark long US yield."),
        dict(id="de_10y_bund", category="rates", name="German 10-year government bond yield", fred_id="IRLTLT01DEM156N", suffix="%", change_unit="pp", explanation="Long German sovereign yield."),
        dict(id="yield_curve", category="rates", name="10y minus 2y Treasury spread", fred_id="T10Y2Y", suffix=" pp", change_unit="pp", state_override=lambda v, p: "high" if v < 0 else state_band(p), explanation="US curve slope."),
        dict(id="mortgage_30y", category="rates", name="US 30-year fixed mortgage rate", fred_id="MORTGAGE30US", suffix="%", change_unit="pp", explanation="Average US mortgage offer rate."),
        dict(id="t5y5y_inflation", category="inflation", name="5y5y forward inflation expectation", fred_id="T5YIFR", suffix="%", change_unit="pp", explanation="Market-implied long-run inflation."),
        dict(id="us_unemployment", category="labour", name="US unemployment rate", fred_id="UNRATE", suffix="%", change_unit="pp", monthly_calendar=True, explanation="US jobless rate."),
        dict(
            id="se_unemployment",
            category="labour",
            name="Swedish unemployment rate",
            fred_id="LRHUTTTTSEM156S",
            suffix="%",
            change_unit="pp",
            monthly_calendar=True,
            explanation="Sweden harmonised unemployment rate (OECD via FRED).",
        ),
        dict(id="sahm", category="labour", name="Sahm rule indicator", fred_id="SAHMREALTIME", suffix=" pp", change_unit="pp", monthly_calendar=True, explanation="Recession-risk context from unemployment momentum."),
        dict(id="jobless_claims", category="labour", name="US initial jobless claims (4-week avg)", fred_id="IC4WSA", suffix="", change_unit="level", explanation="Weekly layoff filings, smoothed."),
        dict(id="consumer_sentiment", category="labour", name="US consumer sentiment", fred_id="UMCSENT", suffix="", change_unit="pts", explanation="University of Michigan index."),
        dict(id="housing_starts", category="labour", name="US housing starts", fred_id="HOUST", suffix="", change_unit="level", explanation="New residential construction pace."),
        dict(
            id="us_federal_debt_gdp",
            category="debt",
            name="US federal debt ÷ GDP",
            fred_id="GFDEGDQ188S",
            suffix="% of GDP",
            change_unit="pp",
            as_of_q=True,
            change_frequency="quarterly",
            explanation="Federal debt as share of GDP.",
        ),
        dict(
            id="us_interest_payments_gdp",
            category="debt",
            name="US federal interest payments ÷ GDP",
            fred_id="FYOIGDA188S",
            suffix="% of GDP",
            change_unit="pp",
            as_of_y=True,
            frequency_label="Annual",
            change_frequency="annual",
            explanation="Interest on federal debt vs GDP.",
        ),
        dict(
            id="us_household_debt_service",
            category="debt",
            name="US household debt service ratio",
            fred_id="TDSP",
            suffix="% of disp. income",
            change_unit="pp",
            as_of_q=True,
            change_frequency="quarterly",
            explanation="Debt payments vs disposable income.",
        ),
        dict(id="vix", category="fear", name="VIX (volatility index)", fred_id="VIXCLS", suffix="", change_unit="pts", feeds_rules=True, rulebook_href=fear_href, explanation="Equity volatility expectations."),
        dict(id="wti_oil", category="oil", name="WTI crude oil", fred_id="DCOILWTICO", suffix=" USD/bbl", change_unit="pct", explanation="US oil benchmark."),
        dict(id="brent_oil", category="oil", name="Brent crude oil", fred_id="DCOILBRENTEU", suffix=" USD/bbl", change_unit="pct", explanation="International oil benchmark."),
        dict(id="baa_spread", category="credit", name="Moody's Baa corporate vs 10y Treasury", fred_id="BAA10Y", suffix="%", change_unit="pp", explanation="Credit risk premium."),
        dict(id="dxy", category="fx", name="Broad US dollar index", fred_id="DTWEXBGS", suffix="", change_unit="pts", explanation="Trade-weighted USD."),
        dict(id="stress_fsi", category="credit", name="St. Louis Fed financial stress index", fred_id="STLFSI4", suffix="", change_unit="pts", explanation="Composite financial stress."),
        dict(
            id="nfci",
            category="credit",
            name="Chicago Fed National Financial Conditions Index",
            fred_id="NFCI",
            suffix="",
            change_unit="pts",
            explanation="Aggregated financial conditions (negative = looser than average).",
        ),
        dict(
            id="t10y3m_spread",
            category="rates",
            name="10-year minus 3-month Treasury spread",
            fred_id="T10Y3M",
            suffix=" pp",
            change_unit="pp",
            state_override=lambda v, p: "high" if v < 0 else state_band(p),
            explanation="Yield-curve slope; inversions often precede recessions with a lag (research, not timing).",
        ),
    ]
    for spec in fred_specs:
        b, e = ctx.build_fred_box(spec, ctx.fetch)
        if b:
            if spec.get("as_of_q"):
                b["as_of"] = quarter_label(b["as_of"])
                b["frequency_label"] = "Quarterly"
            elif spec.get("as_of_y"):
                b["as_of"] = year_label(b["as_of"])
                b["frequency_label"] = spec.get("frequency_label", "Annual")
            if spec["id"] == "jobless_claims":
                b["value_display"] = f"{b['value']:,.0f} (4-week avg)"
                b["frequency_label"] = "Weekly (4-week average)"
                b["change_frequency"] = "weekly"
            if spec["id"] == "housing_starts":
                b["value_display"] = f"{b['value']:,.0f}k units (SAAR)"
                b["frequency_label"] = "Monthly"
                for key in ("change_1m_label", "change_1y_label"):
                    lab = b.get(key)
                    if lab and lab.startswith("1 mo:"):
                        b[key] = lab.replace("1 mo:", "1 mo (thousand units, SAAR):", 1)
                    elif lab and lab.startswith("1 yr:"):
                        b[key] = lab.replace("1 yr:", "1 yr (thousand units, SAAR):", 1)
            if spec["id"] == "se_unemployment":
                b["source_name"] = "OECD via FRED LRHUTTTTSEM156S"
            built[spec["id"]] = b
        else:
            skipped.append({"id": spec["id"], "reason": e})

    skipped.append({"id": "ea_unemployment", "reason": "no current euro-area unemployment series on FRED (verified Dec 2026)"})
    skipped.append({"id": "oecd_cli_global", "reason": "FRED OECDLOLITOAASTSAM ends 2022-11; no free current global CLI"})
    skipped.append({"id": "se_government_debt_gdp", "reason": "no clean free Swedish central-government-debt/GDP series on FRED or Riksbank SWEA"})
    skipped.append({"id": "data_center_construction", "reason": "no free Census data-center-only construction category on FRED (TLBSCONS not found)"})

    reg_pair(ctx.build_monthly_inflation_yoy("us_cpi_yoy", "US CPI inflation (year on year)", "CPIAUCSL", "US consumer inflation."))
    reg_pair(ctx.build_monthly_inflation_yoy("ea_hicp_yoy", "Euro area HICP inflation (year on year)", "CP0000EZ19M086NEST", "Euro-area inflation."))
    if ctx.fetch:
        try:
            cpif_hist, scb_page, scb_api = fetch_scb_cpif_yoy_history()
            cpif_hist = sorted(cpif_hist, key=lambda x: x[0])
            as_of, value = cpif_hist[-1]
            ch_m, ch_y, _ = changes_on_monthly_series(cpif_hist, as_of)
            box = dict(
                id="se_cpif_yoy",
                category="inflation",
                name="Swedish CPIF inflation (year on year)",
                value=round(value, 2),
                value_display=f"{value:.2f}%",
                as_of=as_of,
                frequency_label="Monthly",
                change_frequency="monthly",
                source_provider="Statistics Sweden",
                source_name="SCB KPIF 12-month change (TAB6590)",
                source_url=scb_page,
                series_id="TAB6590",
                feeds_rules=False,
                info_only=True,
                explanation="Sweden’s CPIF (KPIF) year-on-year change from Statistics Sweden PxWeb.",
                formula_note="SCB table TAB6590, contents code 000007ZM (CPIF, annual changes, 2020=100).",
                _hist_for_windows=cpif_hist,
                _provenance=ctx.prov_meta("Statistics Sweden", "TAB6590", scb_page, scb_api, cpif_hist),
            )
            apply_change_labels(box, ch_m=ch_m, ch_y=ch_y, unit="pp")
            ctx.attach_context(box, cpif_hist, value)
            built["se_cpif_yoy"] = box
        except Exception as ex:
            skipped.append({"id": "se_cpif_yoy", "reason": str(ex)})
    else:
        skipped.append({"id": "se_cpif_yoy", "reason": "requires live SCB fetch (rebuild with fetch)"})

    m2_box, e = build_yoy_monthly_levels(ctx.fetch_fred, ctx.sorted_series, "m2_yoy", "US M2 money supply (YoY)", "M2SL", "Broad money growth.", "rates")
    if m2_box:
        hist = m2_box.pop("_fred_hist")
        page, dl, sid = m2_box.pop("_prov")
        ch_m, ch_y, _ = changes_on_monthly_series(hist, hist[-1][0])
        m2_box["change_frequency"] = "monthly"
        apply_change_labels(m2_box, ch_m=ch_m, ch_y=ch_y, unit="pp")
        m2_box["_hist_for_windows"] = hist
        m2_box["_provenance"] = ctx.prov_meta("FRED", sid, page, dl, hist)
        ctx.attach_context(m2_box, hist, m2_box["value"])
        built["m2_yoy"] = m2_box
    else:
        skipped.append({"id": "m2_yoy", "reason": e})

    walcl, e = build_levels_yoy_pct(ctx.fetch_fred, ctx.sorted_series, "fed_balance_sheet_yoy", "Fed balance sheet (total assets, YoY)", "WALCL", "Federal Reserve H.4.1 assets.", "rates")
    if walcl:
        hist = walcl.pop("_fred_hist")
        page, dl, sid = walcl.pop("_prov")
        walcl["_hist_for_windows"] = hist
        walcl["_provenance"] = ctx.prov_meta("FRED", sid, page, dl, walcl.pop("_provenance_series"))
        ctx.attach_context(walcl, hist, walcl["value"])
        built["fed_balance_sheet_yoy"] = walcl
    else:
        skipped.append({"id": "fed_balance_sheet_yoy", "reason": e})

    yoy_specs = [
        ("us_productivity_yoy", "US labour productivity (YoY)", "OPHNFB", "Nonfarm business output per hour.", "ai_watch"),
        ("us_electricity_ip_yoy", "US electric power IP (YoY)", "IPG2211S", "Industrial production: utilities — electric.", "ai_watch"),
        ("us_semiconductor_ip_yoy", "US semiconductor IP (YoY)", "IPG3344S", "Industrial production: semiconductors.", "ai_watch"),
        (
            "us_it_equipment_investment_yoy",
            "US information processing equipment investment (YoY)",
            "Y034RC1Q027SBEA",
            "Private fixed investment: information processing equipment (nominal, BEA via FRED).",
            "ai_watch",
        ),
        (
            "us_software_investment_yoy",
            "US software investment (YoY)",
            "B985RC1Q027SBEA",
            "Private fixed investment: intellectual property products — software (nominal).",
            "ai_watch",
        ),
    ]
    for iid, name, sid, expl, cat in yoy_specs:
        try:
            levels, page, dl = ctx.fetch_fred(sid)
            hist = ctx.sorted_series(levels)
            yoy = yoy_percent_history(hist)
            if len(yoy) < 8:
                skipped.append({"id": iid, "reason": "insufficient YoY history"})
                continue
            as_of, value = yoy[-1]
            if sid.endswith("BEA") or sid == "OPHNFB":
                ch_m, ch_y = changes_on_quarterly_series(yoy, as_of)
                ch_freq = "quarterly"
                as_of_l = quarter_label(as_of)
            else:
                ch_m, ch_y = changes_on_daily_series(yoy, as_of)
                ch_freq = "monthly"
                as_of_l = as_of[:7]
            box = dict(
                id=iid,
                category=cat,
                name=name,
                value=round(value, 2),
                value_display=f"{value:.2f}% YoY",
                as_of=as_of_l,
                frequency_label="Quarterly" if ch_freq == "quarterly" else "Monthly",
                change_frequency=ch_freq,
                source_provider="FRED",
                source_name=f"FRED {sid}",
                source_url=page,
                series_id=sid,
                feeds_rules=False,
                info_only=True,
                explanation=expl,
                formula_note=f"Year-on-year % change in FRED {sid} (index or level).",
                _hist_for_windows=yoy,
                _provenance=ctx.prov_meta("FRED", sid, page, dl, yoy),
            )
            apply_change_labels(box, ch_m=ch_m, ch_y=ch_y, unit="pp")
            ctx.attach_context(box, yoy, value)
            built[iid] = box
        except Exception as ex:
            skipped.append({"id": iid, "reason": str(ex)})

    for asset in (
        dict(id="bitcoin", name="Bitcoin (USD)", fred_id="CBBTCUSD", category="crypto", usd=True, round=0, explanation="Bitcoin USD."),
        dict(id="gold", name="Gold futures (USD)", yahoo="GC=F", category="commodities", usd=True, round=0, yahoo_daily_chunked=True, yahoo_start_year=2000, explanation="COMEX gold."),
    ):
        res = ctx.build_price_asset(asset)
        if not res[0] and asset["id"] == "bitcoin":
            res = ctx.build_price_asset({**asset, "fred_id": None, "yahoo": "BTC-USD", "source_name": "Yahoo Finance BTC-USD"})
        reg_pair(res)

    reg_pair(ctx.build_riksbank_policy())

    if ctx.fetch:
        reg_pair(
            build_yahoo_pair_ratio(
                ctx.fetch_yahoo_daily_chunked,
                ctx.sorted_series,
                ctx.attach_context,
                ctx.prov_meta,
                box_id="rsp_spy_relative",
                name="Equal-weight vs cap-weight S&P 500 (RSP ÷ SPY)",
                num_sym="RSP",
                den_sym="SPY",
                explanation="RSP/SPY ratio: rising trend suggests broader participation than mega-cap leadership.",
                category="fear",
            )
        )
        reg_pair(
            build_yahoo_pair_ratio(
                ctx.fetch_yahoo_daily_chunked,
                ctx.sorted_series,
                ctx.attach_context,
                ctx.prov_meta,
                box_id="xly_xlp_relative",
                name="Cyclicals vs defensives (XLY ÷ XLP)",
                num_sym="XLY",
                den_sym="XLP",
                explanation="Consumer discretionary vs staples ratio as a risk-appetite proxy.",
                category="fear",
            )
        )

    for iid, series, name, suffix, explanation in (
        ("sek_eur", "SEKEURPMI", "SEK per EUR", " SEK/EUR", "Riksbank nominal exchange rate."),
        ("sek_usd", "SEKUSDPMI", "SEK per USD", " SEK/USD", "Riksbank nominal exchange rate."),
        ("se_10y_gov", "SEGVB10YC", "Swedish 10-year government bond yield", "%", "Riksbank SWEA government benchmark yield."),
    ):
        try:
            data, api = riksbank_observations(series)
            hist = ctx.sorted_series(data)
            as_of, value = hist[-1]
            ch_m, ch_y = changes_on_daily_series(hist, as_of)
            box = dict(
                id=iid,
                category="rates" if "10y" in iid else "fx",
                name=name,
                value=round(value, 4 if "sek" in iid else 2),
                value_display=f"{value:.4f}{suffix}" if "sek" in iid else f"{value:.2f}%",
                as_of=as_of,
                frequency_label="Daily",
                source_provider="Sveriges Riksbank",
                source_name=f"Riksbank SWEA ({series})",
                source_url=ctx.RIKSBANK_PAGE,
                series_id=series,
                change_1m_label=format_change("1 mo", ch_m, unit="pp" if "10y" in iid else "pts"),
                change_1y_label=format_change("1 yr", ch_y, unit="pp" if "10y" in iid else "pts"),
                feeds_rules=False,
                info_only=True,
                explanation=explanation,
                _hist_for_windows=hist,
                _provenance=ctx.prov_meta("Sveriges Riksbank", series, ctx.RIKSBANK_PAGE, api, hist),
            )
            ctx.attach_context(box, hist, value, floor="2000-01")
            built[iid] = box
        except Exception as ex:
            skipped.append({"id": iid, "reason": str(ex)})

    boxes = assemble_boxes(built)
    provenance = {}
    for box in boxes:
        hist = box.pop("_hist_for_windows", None)
        if hist is not None:
            attach_indicator_windows(box, hist, box["value"], box["as_of"], vs_avg_unit=vs_avg_unit_for_box(box))
        extra = box.pop("_prov_extra", None)
        prov = box.pop("_provenance", None)
        if prov:
            provenance[box["id"]] = prov
        elif extra:
            provenance[box["id"]] = extra

    return dict(
        generated_at=ctx.generated_at,
        label="Macro context only — not investment advice. Only VIX and Shiller CAPE feed Open Portfolio rules (v2.3).",
        window_comparison_note=(
            "Short windows show whether something is high or low compared with recent years; long windows show it "
            "against history. They can disagree. Example: CAPE vs 5-yr average vs full history since 1871."
        ),
        valuation_note=extras[0] if extras else None,
        groups=groups_meta(),
        home_strip_ids=HOME_STRIP_IDS,
        indicators=boxes,
        skipped=skipped,
        state_legend=dict(
            low="Below ~33rd percentile vs this series’ history",
            typical="Middle third",
            high="Above ~67th percentile vs this series’ history",
        ),
        _provenance=provenance,
    )