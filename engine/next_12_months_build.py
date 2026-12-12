"""Historical base rates for 6–12 month S&P 500 price returns (not a forecast)."""
import bisect
import datetime as dt
import statistics

COOLING_MONTHS = 6
MIN_COMBINED_EPISODES = 8
LOW_CONFIDENCE_N = 10
START_DATE = "1990-01"


def _ym_to_k(ym: str) -> int:
    y, m = int(ym[:4]), int(ym[5:7])
    return y * 12 + m


def _k_to_ym(k: int) -> str:
    y, m = divmod(k - 1, 12)
    return f"{y}-{m:02d}"


def _month_ends(daily_sorted):
    """Last available date per calendar month."""
    by = {}
    for d, v in daily_sorted:
        ym = d[:7]
        by[ym] = (d, v)
    return sorted((ym, by[ym][0], by[ym][1]) for ym in by)


def _independent_episode_months(match_indices: list[int]) -> list[int]:
    """Greedy cooling-off in month-index space."""
    out = []
    last = None
    for k in sorted(match_indices):
        if last is None or k - last >= COOLING_MONTHS:
            out.append(k)
            last = k
    return out


def _return_stats(vals: list[float]) -> dict | None:
    if not vals:
        return None
    s = sorted(vals)
    n = len(s)
    med = statistics.median(s)
    p10 = s[max(0, int(0.1 * (n - 1)))]
    p90 = s[min(n - 1, int(0.9 * (n - 1)))]
    return dict(
        n=n,
        median=round(med, 2),
        pct_positive=round(100.0 * sum(1 for x in vals if x > 0) / n, 1),
        p10=round(p10, 2),
        p90=round(p90, 2),
        low_confidence=n < LOW_CONFIDENCE_N,
    )


def _vix_bucket(v: float) -> str:
    if v < 15:
        return "<15"
    if v < 20:
        return "15–20"
    if v < 28:
        return "20–28"
    if v < 35:
        return "28–35"
    return ">35"


def _fg_bucket(score: float) -> str:
    if score < 25:
        return "Extreme fear (0–24)"
    if score < 45:
        return "Fear (25–44)"
    if score < 55:
        return "Neutral (45–54)"
    if score < 75:
        return "Greed (55–74)"
    return "Extreme greed (75–100)"


def _drawdown_bucket(dd_pct: float) -> str:
    """dd_pct = percent below 52w high (0–100)."""
    if dd_pct < 5:
        return "0–5%"
    if dd_pct < 10:
        return "5–10%"
    if dd_pct < 20:
        return "10–20%"
    return ">20%"


def _hy_bucket(sp: float) -> str:
    if sp < 4.0:
        return "<4%"
    if sp < 5.0:
        return "4–5%"
    if sp < 6.0:
        return "5–6%"
    if sp < 8.0:
        return "6–8%"
    return ">8%"


def _cape_pct_bucket(pct: float) -> str:
    if pct < 33:
        return "Low (<33rd %ile)"
    if pct < 67:
        return "Middle third"
    return "High (>67th %ile)"


def _nfci_bucket(v: float) -> str:
    if v < -0.5:
        return "Loose (<-0.5)"
    if v > 0.25:
        return "Tight (>0.25)"
    return "Near average"


def _sahm_bucket(v: float) -> str:
    if v >= 0.5:
        return "≥0.5 pp (rule threshold)"
    if v < 0.2:
        return "Low (<0.2 pp)"
    return "Between 0.2–0.5 pp"


def _t10y3m_bucket(v: float) -> str:
    if v < 0:
        return "Inverted (<0)"
    if v < 1.0:
        return "0 to 1 pp"
    return ">1 pp"


def _six_month_pct_bucket(pct: float) -> str:
    if pct < -2:
        return "6m change < −2%"
    if pct > 2:
        return "6m change > +2%"
    return "6m change ±2%"


def _month_end_map(sorted_series):
    m = {}
    for d, v in sorted_series:
        m[d[:7]] = v
    return m


def _latest_month_val(by_ym: dict, ym: str):
    if ym in by_ym:
        return by_ym[ym]
    prior = [k for k in by_ym if k <= ym]
    return by_ym[max(prior)] if prior else None


def _ratio_monthly(num_d, den_d, sorted_series):
    num, den = dict(sorted_series(num_d)), dict(sorted_series(den_d))
    out = {}
    for d in sorted(set(num) & set(den)):
        if den[d]:
            out[d[:7]] = num[d] / den[d]
    return out


def _six_mo_pct_change_monthly(by_ym: dict, ym: str, ym_list: list) -> float | None:
    if ym not in ym_list:
        return None
    i = ym_list.index(ym)
    if i < 6:
        return None
    y0 = ym_list[i - 6]
    if ym not in by_ym or y0 not in by_ym:
        return None
    return 100.0 * (by_ym[ym] / by_ym[y0] - 1.0)


def _y10_chg_bucket(chg_pp: float) -> str:
    if chg_pp < -0.5:
        return "Fell >0.5 pp"
    if chg_pp > 0.5:
        return "Rose >0.5 pp"
    return "Flat ±0.5 pp"


def build_next_12_months(
    fetch_fred,
    fetch_yahoo_daily_chunked,
    sorted_series,
    load_shiller_cape,
    fear_greed_composite_monthly,
    prov_meta,
    fetched_at: str,
    fear_greed_composite_today: int | None = None,
):
    """
    fear_greed_composite_monthly: list of (YYYY-MM, score) or None to skip FG row.
    Returns (payload, provenance, error).
    """
    try:
        gsp_d, gsp_page, gsp_dl = fetch_yahoo_daily_chunked("^GSPC", start_year=1990)
        vix_d, vix_p, vix_dl = fetch_fred("VIXCLS")
        hy_d, hy_p, hy_dl = fetch_fred("BAMLH0A0HYM2")
        y10_d, y10_p, y10_dl = fetch_fred("DGS10")
        cape_d, cape_page, cape_dl = load_shiller_cape()
        nfci_d, nfci_p, nfci_dl = fetch_fred("NFCI")
        sahm_d, sahm_p, sahm_dl = fetch_fred("SAHMREALTIME")
        t3m_d, t3m_p, t3m_dl = fetch_fred("T10Y3M")
        rsp_d, rsp_p, rsp_dl = fetch_yahoo_daily_chunked("RSP", start_year=2005)
        spy_d, spy_p, spy_dl = fetch_yahoo_daily_chunked("SPY", start_year=2005)
        xly_d, xly_p, xly_dl = fetch_yahoo_daily_chunked("XLY", start_year=2005)
        xlp_d, xlp_p, xlp_dl = fetch_yahoo_daily_chunked("XLP", start_year=2005)
    except Exception as e:
        return None, None, str(e)

    gsp_daily = sorted_series(gsp_d)
    months = _month_ends(gsp_daily)
    if len(months) < 150:
        return None, None, "insufficient ^GSPC month-ends"

    ym_list = [m[0] for m in months]
    price_by_ym = {m[0]: m[2] for m in months}
    k_list = [_ym_to_k(ym) for ym in ym_list]

    vix_m = {d[:7]: v for d, v in sorted_series(vix_d)}
    hy_m = {}
    for d, v in sorted_series(hy_d):
        hy_m[d[:7]] = v
    y10_m = {}
    for d, v in sorted_series(y10_d):
        y10_m[d[:7]] = v
    cape_m = dict(cape_d)

    cape_hist_vals = []
    for ym in ym_list:
        if ym in cape_m:
            cape_hist_vals.append(cape_m[ym])
    fg_m = dict(fear_greed_composite_monthly) if fear_greed_composite_monthly else {}
    nfci_m = _month_end_map(sorted_series(nfci_d))
    sahm_m = _month_end_map(sorted_series(sahm_d))
    t3m_m = _month_end_map(sorted_series(t3m_d))
    rsp_spy_m = _ratio_monthly(rsp_d, spy_d, sorted_series)
    xly_xlp_m = _ratio_monthly(xly_d, xlp_d, sorted_series)

    def row_at(i: int, *, require_forward: bool):
        ym = ym_list[i]
        if ym < START_DATE:
            return None
        if require_forward and i + 12 >= len(ym_list):
            return None
        r6 = r12 = None
        if require_forward:
            p0 = price_by_ym[ym]
            p6 = price_by_ym[ym_list[i + 6]]
            p12 = price_by_ym[ym_list[i + 12]]
            r6 = 100.0 * (p6 / p0 - 1.0)
            r12 = 100.0 * (p12 / p0 - 1.0)

        daily_to = months[i][1]
        idx = bisect.bisect_right([x[0] for x in gsp_daily], daily_to)
        window = gsp_daily[max(0, idx - 260) : idx]
        if len(window) < 200:
            return None
        closes = [v for _, v in window]
        ma200 = sum(closes[-200:]) / 200
        high_52 = max(closes[-252:]) if len(closes) >= 252 else max(closes)
        above_200 = closes[-1] >= ma200
        dist_high = 100.0 * closes[-1] / high_52
        dd_pct = 100.0 - dist_high

        if ym not in vix_m:
            return None
        vix = vix_m[ym]
        hy = _latest_month_val(hy_m, ym)
        y10 = _latest_month_val(y10_m, ym)
        ym_3 = ym_list[i - 3] if i >= 3 else None
        y10_chg = (y10 - y10_m[ym_3]) if y10 is not None and ym_3 and ym_3 in y10_m else None

        cape = cape_m.get(ym)
        cape_pct = None
        if cape is not None:
            prior = [cape_m[y] for y in ym_list[: i + 1] if y in cape_m]
            if len(prior) >= 24:
                cape_pct = 100.0 * sum(1 for v in prior if v <= cape) / len(prior)

        fg = fg_m.get(ym)
        if fg is None and fg_m:
            prior_fg = [k for k in fg_m if k <= ym]
            if prior_fg:
                fg = fg_m[max(prior_fg)]
        nfci = _latest_month_val(nfci_m, ym)
        sahm = _latest_month_val(sahm_m, ym)
        t3m = _latest_month_val(t3m_m, ym)
        rsp6 = _six_mo_pct_change_monthly(rsp_spy_m, ym, ym_list)
        xly6 = _six_mo_pct_change_monthly(xly_xlp_m, ym, ym_list)

        return dict(
            ym=ym,
            k=k_list[i],
            r6=r6,
            r12=r12,
            vix=vix,
            vix_b=_vix_bucket(vix),
            fg=fg,
            fg_b=_fg_bucket(fg) if fg is not None else None,
            above_200=above_200,
            ma200_b="Above 200-day" if above_200 else "Below 200-day",
            dd_pct=dd_pct,
            dd_b=_drawdown_bucket(dd_pct),
            hy=hy,
            hy_b=_hy_bucket(hy) if hy is not None else None,
            cape_pct=cape_pct,
            cape_b=_cape_pct_bucket(cape_pct) if cape_pct is not None else None,
            y10_chg=y10_chg,
            y10_chg_b=_y10_chg_bucket(y10_chg) if y10_chg is not None else None,
            nfci=nfci,
            nfci_b=_nfci_bucket(nfci) if nfci is not None else None,
            sahm=sahm,
            sahm_b=_sahm_bucket(sahm) if sahm is not None else None,
            t10y3m=t3m,
            t10y3m_b=_t10y3m_bucket(t3m) if t3m is not None else None,
            rsp6=rsp6,
            rsp6_b=_six_month_pct_bucket(rsp6) if rsp6 is not None else None,
            xly6=xly6,
            xly6_b=_six_month_pct_bucket(xly6) if xly6 is not None else None,
        )

    rows = []
    for i in range(len(ym_list)):
        r = row_at(i, require_forward=True)
        if r:
            rows.append(r)

    if len(rows) < 80:
        return None, None, "too few aligned monthly rows"

    today = None
    for i in range(len(ym_list) - 1, -1, -1):
        snap = row_at(i, require_forward=False)
        if snap:
            today = snap
            break
    if not today:
        today = rows[-1]

    def episodes_for(match_fn):
        idxs = [r["k"] for r in rows if match_fn(r)]
        cool = _independent_episode_months(idxs)
        cool_set = set(cool)
        r6s = [r["r6"] for r in rows if r["k"] in cool_set]
        r12s = [r["r12"] for r in rows if r["k"] in cool_set]
        return cool, _return_stats(r6s), _return_stats(r12s)

    baseline_idxs = _independent_episode_months([r["k"] for r in rows])
    baseline = dict(
        six_month=_return_stats([r["r6"] for r in rows if r["k"] in baseline_idxs]),
        twelve_month=_return_stats([r["r12"] for r in rows if r["k"] in baseline_idxs]),
        label="All months (month-end, independent episodes)",
    )

    conditions = []

    def add_row(cid, name, bucket, match_key, today_bucket, note=None):
        cool, s6, s12 = episodes_for(lambda r, k=match_key, b=today_bucket: r[k] == b)
        conditions.append(
            dict(
                id=cid,
                name=name,
                today_bucket=today_bucket,
                match_field=match_key,
                episodes_n=s6["n"] if s6 else 0,
                six_month=s6,
                twelve_month=s12,
                note=note,
            )
        )

    add_row("vix", "VIX level", today["vix_b"], "vix_b", today["vix_b"])

    fg_today_b = _fg_bucket(fear_greed_composite_today) if fear_greed_composite_today is not None else None
    fg_bucket = fg_today_b or today.get("fg_b")
    if fg_bucket and len(fg_m) >= 24:
        add_row("fear_greed", "Fear & Greed gauge", fg_bucket, "fg_b", fg_bucket)
    elif fg_bucket:
        conditions.append(
            dict(
                id="fear_greed",
                name="Fear & Greed gauge",
                today_bucket=fg_bucket,
                skipped=True,
                skip_reason="Fewer than 24 month-end composite scores — base rates omitted.",
            )
        )
    else:
        conditions.append(
            dict(
                id="fear_greed",
                name="Fear & Greed gauge",
                skipped=True,
                skip_reason="No fear & greed composite for latest month.",
            )
        )

    add_row("ma200", "S&P 500 vs 200-day average (^GSPC)", today["ma200_b"], "ma200_b", today["ma200_b"])
    add_row("drawdown", "Drawdown from 52-week high (^GSPC)", today["dd_b"], "dd_b", today["dd_b"])

    if today.get("hy_b"):
        add_row("hy_spread", "US high-yield OAS", today["hy_b"], "hy_b", today["hy_b"])
    else:
        conditions.append(dict(id="hy_spread", name="US high-yield OAS", skipped=True, skip_reason="No HY spread for latest month."))

    if today.get("cape_b"):
        add_row(
            "cape_percentile",
            "Shiller CAPE percentile (full history)",
            today["cape_b"],
            "cape_b",
            today["cape_b"],
            note="CAPE is a slow measure; 12-month outcomes often look unrelated — that is intentional context.",
        )

    if today.get("y10_chg_b"):
        add_row("y10_3m_change", "US 10-year yield, 3-month change", today["y10_chg_b"], "y10_chg_b", today["y10_chg_b"])

    if today.get("nfci_b"):
        add_row("nfci", "Chicago Fed NFCI", today["nfci_b"], "nfci_b", today["nfci_b"])
    if today.get("sahm_b"):
        add_row("sahm", "Sahm rule indicator", today["sahm_b"], "sahm_b", today["sahm_b"])
    if today.get("t10y3m_b"):
        add_row(
            "t10y3m",
            "10y−3m Treasury spread (FRED T10Y3M; not NY Fed model)",
            today["t10y3m_b"],
            "t10y3m_b",
            today["t10y3m_b"],
            note="NY Fed 12-month recession probability is not republished here; we use the observable spread instead.",
        )
    if today.get("rsp6_b"):
        add_row("rsp_spy_6m", "RSP÷SPY ratio, 6-month change", today["rsp6_b"], "rsp6_b", today["rsp6_b"])
    if today.get("xly6_b"):
        add_row("xly_xlp_6m", "XLY÷XLP ratio, 6-month change", today["xly6_b"], "xly6_b", today["xly6_b"])

    # Combined mix: top fear-signal buckets active today (extremes)
    def extremity(r):
        score = 0
        if r["vix_b"] in (">35", "28–35"):
            score += 2
        if r["dd_b"] in ("10–20%", ">20%"):
            score += 2
        if not r["above_200"]:
            score += 1
        if r.get("fg") is not None and r["fg"] < 25:
            score += 1
        if r.get("hy") is not None and r["hy"] >= 6:
            score += 1
        return score

    today_score = extremity(today)
    mix_fields = []
    if today["vix_b"] in (">35", "28–35"):
        mix_fields.append(("vix_b", today["vix_b"]))
    if today["dd_b"] in ("10–20%", ">20%"):
        mix_fields.append(("dd_b", today["dd_b"]))
    if not today["above_200"]:
        mix_fields.append(("ma200_b", today["ma200_b"]))
    if today.get("fg") is not None and today["fg"] < 45:
        mix_fields.append(("fg_b", today["fg_b"]))
    mix_fields = mix_fields[:3]

    combined = None
    if len(mix_fields) >= 2:

        def mix_match(r):
            return sum(1 for k, b in mix_fields if r.get(k) == b) >= min(2, len(mix_fields))

        cool, s6, s12 = episodes_for(mix_match)
        desc = " + ".join(f"{k}:{b}" for k, b in mix_fields)
        if s6 and s6["n"] >= MIN_COMBINED_EPISODES:
            combined = dict(
                description=f"Today's mix (≥2 of {len(mix_fields)} active fear-leaning buckets)",
                fields=[dict(field=k, bucket=b) for k, b in mix_fields],
                episodes_n=s6["n"],
                six_month=s6,
                twelve_month=s12,
            )
        else:
            combined = dict(
                too_few=True,
                message="Too few similar periods to say (need ≥8 independent episodes).",
                fields=[dict(field=k, bucket=b) for k, b in mix_fields],
                episodes_n=s6["n"] if s6 else 0,
            )

    payload = dict(
        id="next-12-months",
        title="What history says about the next 6–12 months",
        as_of=today["ym"],
        fetched_at=fetched_at,
        info_only=True,
        feeds_rules=False,
        methodology_note=(
            "Historical base rates only: month-end dates, S&P 500 **price return** (Yahoo Finance ^GSPC, "
            "dividends excluded), forward 6- and 12-calendar-month moves. Independent episodes use a "
            f"{COOLING_MONTHS}-month cooling-off gap. Today's condition buckets use the latest aligned "
            f"month-end ({today['ym']}); the return panel excludes the most recent 12 months where outcomes "
            "are not yet known. Not a forecast."
        ),
        disclaimer=(
            "Past US large-cap price paths do not guarantee future results. Open Portfolio's tradable rules still "
            "use only VIX (§4a) and CAPE (§5)."
        ),
        data_sources=dict(
            sp500="Yahoo Finance ^GSPC (price return)",
            vix="FRED VIXCLS",
            hy_spread="FRED BAMLH0A0HYM2",
            yield_10y="FRED DGS10",
            nfci="FRED NFCI",
            sahm="FRED SAHMREALTIME",
            yield_curve="FRED T10Y3M (NY Fed probability not used)",
            breadth="Yahoo RSP÷SPY",
            cyclicals_defensives="Yahoo XLY÷XLP",
            cape="Shiller ie_data.xls",
        ),
        sample_range=dict(start=rows[0]["ym"], end=today["ym"], monthly_rows=len(rows)),
        baseline=baseline,
        conditions=conditions,
        combined_mix=combined,
        read_more_href="/indicators/next-12-months/",
        essay_href="/indicators/why-the-past-may-not-repeat/",
    )
    prov = dict(
        generated_at=fetched_at,
        sp500=prov_meta("Yahoo Finance", "^GSPC", gsp_page, gsp_dl, gsp_daily[-60:]),
        vix=prov_meta("FRED", "VIXCLS", vix_p, vix_dl, sorted_series(vix_d)[-60:]),
        cape=prov_meta("Shiller", "CAPE", cape_page, cape_dl, sorted_series(cape_d)[-60:]),
    )
    return payload, prov, None