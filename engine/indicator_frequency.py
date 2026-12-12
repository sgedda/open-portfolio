"""Change-label periods by observation frequency."""
from indicator_math import (
    add_months,
    calendar_offset,
    changes_on_daily_series,
    changes_on_monthly_series,
    format_change,
    month_key,
    parse_obs_date,
    value_on_or_before,
)


def infer_change_frequency(box) -> str:
    if box.get("change_frequency"):
        return box["change_frequency"]
    fl = (box.get("frequency_label") or "").lower()
    if "annual" in fl or box.get("id") == "us_interest_payments_gdp":
        return "annual"
    if "quarter" in fl:
        return "quarterly"
    if "week" in fl:
        return "weekly"
    if "daily" in fl or "day" in fl:
        return "daily"
    if "month" in fl:
        return "monthly"
    return "daily"


def quarter_key(obs_date: str) -> str:
    d = parse_obs_date(obs_date)
    return f"{d.year}-Q{(d.month - 1) // 3 + 1}"


def changes_on_quarterly_series(series, as_of: str):
    """Exact prior quarter and four quarters ago on aligned quarterly dates."""
    qmap = {}
    for d, v in series:
        qmap[quarter_key(d)] = (d, v)
    qk = quarter_key(as_of)
    if qk not in qmap:
        return None, None
    _, v = qmap[qk]
    y, qnum = int(qk[:4]), int(qk.split("Q", 1)[1])
    pq = qnum - 1 if qnum > 1 else 4
    py = y if qnum > 1 else y - 1
    prev_qk = f"{py}-Q{pq}"
    y4, q4 = y - 1, qnum
    y4qk = f"{y4}-Q{q4}"
    _, v1 = qmap.get(prev_qk, (None, None))
    _, v4 = qmap.get(y4qk, (None, None))
    ch_q = round(v - v1, 4) if v1 is not None else None
    ch_y = round(v - v4, 4) if v4 is not None else None
    return ch_q, ch_y


def changes_on_weekly_levels(series, as_of: str):
    """Prior week and ~52 weeks earlier on weekly levels (exact prior row)."""
    keys = [d for d, _ in series]
    smap = dict(series)
    if as_of not in smap:
        return None, None
    idx = keys.index(as_of)
    v = smap[as_of]
    ch_1w = None
    ch_52 = None
    if idx >= 1:
        ch_1w = round(v - smap[keys[idx - 1]], 4)
    if idx >= 52:
        ch_52 = round(v - smap[keys[idx - 52]], 4)
    return ch_1w, ch_52


def yoy_weekly_exact_52w(levels_hist):
    """YoY % on weekly levels using exactly 52 observations back."""
    out = []
    keys = [d for d, _ in levels_hist]
    smap = dict(levels_hist)
    for i, d in enumerate(keys):
        if i < 52:
            continue
        base = smap[keys[i - 52]]
        v = smap[d]
        if base:
            out.append((d, 100.0 * (v / base - 1.0)))
    return out


def apply_change_labels(box, *, ch_m, ch_y, unit: str):
    freq = infer_change_frequency(box)
    if freq == "quarterly":
        box["change_1m_label"] = format_change("1 qtr", ch_m, unit=unit)
        box["change_1y_label"] = format_change("1 yr", ch_y, unit=unit)
    elif freq == "annual":
        box["change_1m_label"] = None
        box["change_1y_label"] = format_change("1 yr", ch_y, unit=unit)
    else:
        box["change_1m_label"] = format_change("1 mo", ch_m, unit=unit)
        box["change_1y_label"] = format_change("1 yr", ch_y, unit=unit)


def attach_changes_for_box(box, hist, as_of, *, unit: str, monthly_calendar: bool = False):
    freq = infer_change_frequency(box)
    if freq == "annual":
        ch_m = None
        end = parse_obs_date(as_of)
        _, v0 = value_on_or_before(hist, end)
        _, v1 = value_on_or_before(hist, calendar_offset(end, years=-1))
        ch_y = round(v0 - v1, 4) if v0 is not None and v1 is not None else None
    elif freq == "quarterly":
        ch_m, ch_y = changes_on_quarterly_series(hist, as_of)
    elif monthly_calendar or box.get("change_frequency") == "monthly" or freq == "monthly":
        monthly = [(month_key(d), v) for d, v in hist]
        ch_m, ch_y, _ = changes_on_monthly_series(monthly, month_key(as_of))
    elif freq == "weekly":
        ch_m, ch_y = changes_on_weekly_levels(hist, as_of)
    elif freq == "daily" and unit == "pct":
        end = parse_obs_date(as_of)
        _, v0 = value_on_or_before(hist, end)
        _, v1 = value_on_or_before(hist, calendar_offset(end, months=-1))
        _, v12 = value_on_or_before(hist, calendar_offset(end, years=-1))
        ch_m = round(100.0 * (v0 / v1 - 1.0), 4) if v0 is not None and v1 else None
        ch_y = round(100.0 * (v0 / v12 - 1.0), 4) if v0 is not None and v12 else None
    else:
        ch_m, ch_y = changes_on_daily_series(hist, as_of)
    apply_change_labels(box, ch_m=ch_m, ch_y=ch_y, unit=unit)
    box["change_1m"] = ch_m
    box["change_1y"] = ch_y