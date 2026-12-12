"""Calendar-month logic and percentile labels for the indicators dashboard."""
import bisect
import datetime as dt


def month_key(d: str) -> str:
    return d[:7] if len(d) >= 7 else d


def add_months(ym: str, delta: int) -> str:
    y, m = int(ym[:4]), int(ym[5:7])
    m += delta
    while m < 1:
        m += 12
        y -= 1
    while m > 12:
        m -= 12
        y += 1
    return f"{y}-{m:02d}"


def levels_by_calendar_month(series):
    """Last observation per calendar month (YYYY-MM)."""
    by_m = {}
    for d, v in sorted(series, key=lambda x: x[0]):
        by_m[month_key(d)] = float(v)
    return by_m


def yoy_from_monthly_levels(by_month):
    """YoY % only when both calendar months exist (exact 12-month gap)."""
    yoy = []
    for ym in sorted(by_month):
        prev = add_months(ym, -12)
        if prev not in by_month:
            continue
        yoy.append((ym, 100.0 * (by_month[ym] / by_month[prev] - 1.0)))
    return yoy


def value_at_calendar_month(series, ym: str):
    """Exact YYYY-MM key in monthly series list, or None."""
    smap = dict(series)
    if ym in smap:
        return smap[ym]
    return None


def changes_on_monthly_series(series, as_of: str):
    """1m / 1y deltas using exact calendar months; None if a month is missing."""
    ym = month_key(as_of)
    v = value_at_calendar_month(series, ym)
    if v is None:
        return None, None, None
    prev_1 = add_months(ym, -1)
    prev_12 = add_months(ym, -12)
    m1 = value_at_calendar_month(series, prev_1)
    m12 = value_at_calendar_month(series, prev_12)
    ch_m = round(v - m1, 4) if m1 is not None else None
    ch_y = round(v - m12, 4) if m12 is not None else None
    return ch_m, ch_y, ym


def parse_obs_date(d):
    if len(d) == 4 and d.isdigit():
        return dt.date(int(d), 6, 15)
    if "-Q" in d:
        y = int(d[:4])
        q = int(d.split("Q", 1)[1][:1])
        month = min(12, (q - 1) * 3 + 2)
        return dt.date(y, month, 15)
    if len(d) == 7 and d[4] == "-":
        return dt.date(int(d[:4]), int(d[5:7]), 1)
    return dt.date.fromisoformat(d[:10])


def value_on_or_before(series, target_date: dt.date):
    keys = [k for k, _ in series]
    smap = dict(series)
    t = target_date.isoformat()
    j = bisect.bisect_right(keys, t) - 1
    if j < 0:
        return None, None
    return keys[j], smap[keys[j]]


def calendar_offset(end: dt.date, months: int = 0, years: int = 0) -> dt.date:
    import calendar

    y, m, d = end.year, end.month, end.day
    m += months + years * 12
    while m < 1:
        m += 12
        y -= 1
    while m > 12:
        m -= 12
        y += 1
    last = calendar.monthrange(y, m)[1]
    return dt.date(y, m, min(d, last))


def changes_on_daily_series(series, as_of: str):
    """Calendar 1-month and 1-year lookbacks on daily (or irregular) series."""
    end = parse_obs_date(as_of)
    _, v = value_on_or_before(series, end)
    if v is None:
        return None, None
    _, v1 = value_on_or_before(series, calendar_offset(end, months=-1))
    _, v12 = value_on_or_before(series, calendar_offset(end, years=-1))
    ch_m = round(v - v1, 4) if v1 is not None else None
    ch_y = round(v - v12, 4) if v12 is not None else None
    return ch_m, ch_y


def format_change(period: str, value, *, unit: str) -> str | None:
    if value is None:
        return None
    if unit == "pp":
        return f"{period}: {value:+.2f} pp"
    if unit == "pct":
        return f"{period}: {value:+.1f}%"
    if unit == "pts":
        return f"{period}: {value:+.2f} pts"
    if unit == "level":
        return f"{period}: {value:+.2f}"
    return f"{period}: {value:+.2f}{unit}"


def history_start_year(series, floor_ym: str | None = "1990-01") -> str:
    if not series:
        return (floor_ym or "1990-01")[:4]
    first = month_key(series[0][0])
    if floor_ym is None:
        return first[:4]
    return max(first, floor_ym)[:4]


def percentile_in_history(history, value, start_ym: str | None = "1990-01"):
    """Empirical share of values <= value. start_ym=None uses every point in history."""
    if start_ym is None:
        hist = [float(v) for _, v in history if isinstance(v, (int, float))]
        since = history_start_year(history, None)
    else:
        cutoff = start_ym
        hist = [v for d, v in history if month_key(d) >= cutoff and isinstance(v, (int, float))]
        since = history_start_year(history, start_ym)
    if not hist:
        return None, since
    pct = 100.0 * sum(1 for v in hist if v <= value) / len(hist)
    return pct, since


def state_band(pct):
    if pct is None:
        return "typical"
    if pct < 33:
        return "low"
    if pct < 67:
        return "typical"
    return "high"


def pct_label(pct, since_year: str, short_history_note: str | None = None):
    if pct is None:
        return short_history_note or ""
    base = (
        f"higher than {pct:.0f}% of readings since {since_year}"
        if pct >= 50
        else f"lower than {100 - pct:.0f}% of readings since {since_year}"
    )
    if short_history_note:
        return f"{base} ({short_history_note})"
    return base