"""Open Portfolio Fear & Greed gauge — transparent composite (not CNN's index)."""
import bisect
import datetime as dt

WINDOW_YEARS = 5


def _label_for_score(score: int) -> tuple[str, str]:
    if score < 25:
        return "Extreme fear", "extreme_fear"
    if score < 45:
        return "Fear", "fear"
    if score < 55:
        return "Neutral", "neutral"
    if score < 75:
        return "Greed", "greed"
    return "Extreme greed", "extreme_greed"


def _pct_in_window(history, as_of: str, value: float, *, years: int = WINDOW_YEARS) -> float | None:
    end = dt.date.fromisoformat(as_of[:10])
    start = end - dt.timedelta(days=years * 365 + 30)
    window_vals = [v for d, v in history if start <= dt.date.fromisoformat(d[:10]) <= end]
    if len(window_vals) < 30:
        return None
    return 100.0 * sum(1 for v in window_vals if v <= value) / len(window_vals)


def _greed_score_from_percentile(pct: float, *, invert: bool) -> float:
    return (100.0 - pct) if invert else pct


def _ma_at(series, idx: int, window: int) -> float | None:
    if idx + 1 < window:
        return None
    vals = [series[i][1] for i in range(idx - window + 1, idx + 1)]
    return sum(vals) / len(vals)


def _ret_at(series, idx: int, days: int) -> float | None:
    if idx < days:
        return None
    v0, v1 = series[idx][1], series[idx - days][1]
    if not v1:
        return None
    return 100.0 * (v0 / v1 - 1.0)


def build_fear_greed(fetch_fred, fetch_yahoo_daily_chunked, sorted_series, prov_meta, fetched_at: str):
    try:
        vix_d, vix_p, vix_dl = fetch_fred("VIXCLS")
        sp_d, sp_p, sp_dl = fetch_fred("SP500")
        hy_d, hy_p, hy_dl = fetch_fred("BAMLH0A0HYM2")
    except Exception as e:
        return None, None, f"core FRED fetch failed: {e}"

    gold_d, gold_p, gold_dl = {}, "", ""
    gold_note = None
    try:
        gold_d, gold_p, gold_dl = fetch_yahoo_daily_chunked("GC=F", start_year=2018)
    except Exception as e:
        gold_note = f"safe-haven leg (gold) omitted: {e}"

    vix = sorted_series(vix_d)
    sp = sorted_series(sp_d)
    hy = sorted_series(hy_d)
    gold = sorted_series(gold_d) if gold_d else []

    vix_m, hy_m, gold_m = dict(vix), dict(hy), dict(gold)
    sp_dates = [d for d, _ in sp]

    dates = sorted(set(vix_m) & set(hy_m) & set(sp_dates))
    if len(dates) < 300:
        return None, None, "insufficient aligned daily history"

    daily_metrics = []
    for d in dates:
        sk = bisect.bisect_right(sp_dates, d) - 1
        if sk < 0:
            continue
        vk = bisect.bisect_right([x[0] for x in vix], d) - 1
        if vk < 49:
            continue
        vix_ratio = vix[vk][1] / _ma_at(vix, vk, 50)
        ma125 = _ma_at(sp, sk, 125)
        if not ma125:
            continue
        mom = 100.0 * (sp[sk][1] / ma125 - 1.0)
        ret_sp = _ret_at(sp, sk, 20)
        ret_gold = None
        if gold:
            gk = bisect.bisect_right([x[0] for x in gold], d) - 1
            if gk >= 20:
                ret_gold = _ret_at(gold, gk, 20)
        safe_haven = (ret_sp - ret_gold) if ret_sp is not None and ret_gold is not None else None
        high_52 = max(sp[max(0, sk - 251) : sk + 1], key=lambda x: x[1])[1]
        dist_high = 100.0 * sp[sk][1] / high_52

        daily_metrics.append(
            dict(
                date=d,
                vix_vs_ma50=vix_ratio,
                momentum_pct=mom,
                hy_spread=hy_m[d],
                safe_haven_sp_minus_gold=safe_haven,
                distance_from_52w_high_pct=dist_high,
            )
        )

    if len(daily_metrics) < 100:
        return None, None, "too few metric days"

    defs = [
        dict(
            id="vix_vs_ma50",
            name="Volatility vs trend",
            description="VIX divided by its 50-day average (FRED VIXCLS). Higher = more fear.",
            series_id="VIXCLS",
            provider="FRED",
            source_url=vix_p,
            download_url=vix_dl,
            invert=True,
            key="vix_vs_ma50",
        ),
        dict(
            id="momentum_125d",
            name="Market momentum",
            description="S&P 500 vs its 125-day moving average (FRED SP500). Higher = more greed.",
            series_id="SP500",
            provider="FRED",
            source_url=sp_p,
            download_url=sp_dl,
            invert=False,
            key="momentum_pct",
        ),
        dict(
            id="high_yield_spread",
            name="High-yield credit spread",
            description="ICE BofA US High Yield Index OAS (FRED BAMLH0A0HYM2). Higher = more fear.",
            series_id="BAMLH0A0HYM2",
            provider="FRED",
            source_url=hy_p,
            download_url=hy_dl,
            invert=True,
            key="hy_spread",
        ),
        dict(
            id="safe_haven_demand",
            name="Safe-haven demand",
            description="20-trading-day % return on S&P 500 minus 20-day % return on gold (Yahoo GC=F). Lower = more fear.",
            series_id="SP500/GC=F",
            provider="FRED + Yahoo",
            source_url=sp_p,
            download_url=gold_dl or sp_dl,
            invert=True,
            key="safe_haven_sp_minus_gold",
            optional=True,
        ),
        dict(
            id="distance_52w_high",
            name="Distance from 52-week high",
            description="S&P 500 close as % of its trailing 252-trading-day high (FRED SP500). Lower = more fear.",
            series_id="SP500",
            provider="FRED",
            source_url=sp_p,
            download_url=sp_dl,
            invert=False,
            key="distance_from_52w_high_pct",
        ),
    ]

    def metric_series(key):
        return [(m["date"], m[key]) for m in daily_metrics if m.get(key) is not None]

    def composite_on_date(d: str):
        row = next(m for m in daily_metrics if m["date"] == d)
        scores = []
        for spec in defs:
            val = row.get(spec["key"])
            if val is None:
                if not spec.get("optional"):
                    return None
                continue
            pct = _pct_in_window(metric_series(spec["key"]), d, val)
            if pct is None:
                if not spec.get("optional"):
                    return None
                continue
            scores.append(round(_greed_score_from_percentile(pct, invert=spec["invert"])))
        if not scores:
            return None
        return round(sum(scores) / len(scores))

    composite_hist = []
    step = max(1, len(daily_metrics) // 350)
    for m in daily_metrics[::step]:
        c = composite_on_date(m["date"])
        if c is not None:
            composite_hist.append((m["date"], float(c)))
    last = daily_metrics[-1]
    c_last = composite_on_date(last["date"])
    if c_last is None:
        return None, None, "could not score latest composite"
    if not composite_hist or composite_hist[-1][0] != last["date"]:
        composite_hist.append((last["date"], float(c_last)))

    as_of = last["date"]
    composite = int(c_last)
    label, band = _label_for_score(composite)

    def snapshot(offset_days: int):
        target = (dt.date.fromisoformat(as_of[:10]) - dt.timedelta(days=offset_days)).isoformat()
        keys = [m["date"] for m in daily_metrics]
        j = bisect.bisect_right(keys, target) - 1
        if j < 0:
            return None
        c = composite_on_date(keys[j])
        if c is None:
            return None
        lab, _ = _label_for_score(int(c))
        return dict(value=int(c), label=lab, as_of=keys[j])

    components_out = []
    provenance = {}
    for spec in defs:
        val = last.get(spec["key"])
        if val is None:
            continue
        pct = _pct_in_window(metric_series(spec["key"]), as_of, val)
        if pct is None:
            continue
        g = round(_greed_score_from_percentile(pct, invert=spec["invert"]))
        components_out.append(
            dict(
                id=spec["id"],
                name=spec["name"],
                description=spec["description"],
                score=g,
                raw_value=round(val, 4),
                percentile_5y=round(pct, 1),
                inverted=spec["invert"],
                as_of=as_of,
                series_id=spec["series_id"],
                source_url=spec["source_url"],
                provider=spec["provider"],
            )
        )
        provenance[spec["id"]] = prov_meta(
            spec["provider"], spec["series_id"], spec["source_url"], spec.get("download_url", ""), metric_series(spec["key"])
        )

    notes = [gold_note] if gold_note else []
    spark = [{"date": d, "value": v} for d, v in composite_hist]
    if len(spark) > 80:
        spark = spark[:: max(1, len(spark) // 80)]

    monthly_scores = {}
    for m in daily_metrics:
        c = composite_on_date(m["date"])
        if c is not None:
            monthly_scores[m["date"][:7]] = int(c)

    payload = dict(
        id="fear-greed",
        name="Open Portfolio Fear & Greed gauge",
        short_name="Fear & Greed",
        composite=composite,
        label=label,
        label_band=band,
        as_of=as_of,
        fetched_at=fetched_at,
        info_only=True,
        feeds_rules=False,
        methodology_note=(
            "Equal-weighted average of 4–5 inputs, each scored 0–100 (greed) from its trailing five-year percentile "
            "(inverted when higher raw values mean more fear). Inspired by public dashboards; not CNN's proprietary index."
        ),
        disclaimer_cnn=(
            "Open Portfolio Fear & Greed gauge — transparent, cited components — not CNN's Fear & Greed Index."
        ),
        components=components_out,
        components_skipped_notes=[n for n in notes if n],
        history_snapshots=dict(
            previous_close=snapshot(1),
            one_week=snapshot(7),
            one_month=snapshot(30),
            one_year=snapshot(365),
        ),
        composite_sparkline=spark,
        monthly_scores=monthly_scores,
        read_more_href="/indicators/fear-greed/",
        bands=dict(
            extreme_fear=dict(min=0, max=25, label="Extreme fear", color="#dc2626"),
            fear=dict(min=25, max=45, label="Fear", color="#ea580c"),
            neutral=dict(min=45, max=55, label="Neutral", color="#ca8a04"),
            greed=dict(min=55, max=75, label="Greed", color="#65a30d"),
            extreme_greed=dict(min=75, max=100, label="Extreme greed", color="#16a34a"),
        ),
    )
    prov_root = dict(
        generated_at=fetched_at,
        window_years=WINDOW_YEARS,
        component_ids=[c["id"] for c in components_out],
        components=provenance,
    )
    return payload, prov_root, None