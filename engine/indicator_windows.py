"""Precomputed comparison windows for indicator cards."""
import datetime as dt

from indicator_math import month_key, parse_obs_date, state_band


WINDOWS = (
    ("1y", 365, "1-yr", "the last year"),
    ("5y", 365 * 5, "5-yr", "the last 5 years"),
    ("10y", 365 * 10, "10-yr", "the last 10 years"),
    ("full", None, "full", "full history"),
)


def _cutoff_date(as_of: str, days: int | None):
    if days is None:
        return None
    return parse_obs_date(as_of) - dt.timedelta(days=days)


def _series_in_window(hist, as_of: str, days: int | None):
    end = parse_obs_date(as_of)
    if days is None:
        pts = [(d, v) for d, v in hist if parse_obs_date(d) <= end]
        return pts
    start = end - dt.timedelta(days=days)
    return [(d, v) for d, v in hist if start <= parse_obs_date(d) <= end]


def _history_start_label(hist):
    if not hist:
        return "?"
    d = hist[0][0]
    return month_key(d)[:4] if len(d) >= 7 else d[:4]


def _percentile_in(values, current):
    if not values:
        return None
    return 100.0 * sum(1 for v in values if v <= current) / len(values)


def _context_line(pct, span_label: str):
    if pct is None:
        return ""
    if pct >= 50:
        return f"higher than {pct:.0f}% of readings in {span_label}"
    return f"lower than {100 - pct:.0f}% of readings in {span_label}"


def _format_vs_avg(delta, unit: str, avg_label: str):
    if delta is None:
        return None
    if unit == "pp":
        return f"{delta:+.2f} pp above {avg_label} avg" if delta >= 0 else f"{delta:+.2f} pp below {avg_label} avg"
    if unit == "pct":
        return f"{delta:+.1f}% above {avg_label} avg" if delta >= 0 else f"{delta:+.1f}% below {avg_label} avg"
    if unit == "pts":
        return f"{delta:+.2f} pts above {avg_label} avg" if delta >= 0 else f"{delta:+.2f} pts below {avg_label} avg"
    return f"{delta:+.2f} above {avg_label} avg" if delta >= 0 else f"{delta:+.2f} below {avg_label} avg"


def _fmt_range_num(x: float) -> str:
    ax = abs(x)
    if ax >= 1000:
        return f"{x:,.0f}"
    if ax >= 100:
        return f"{x:.0f}"
    if ax >= 10:
        return f"{x:.1f}"
    return f"{x:.2g}"


def _downsample(pts, max_pts=80):
    if len(pts) <= max_pts:
        return pts
    step = max(1, len(pts) // max_pts)
    out = pts[::step]
    if out[-1][0] != pts[-1][0]:
        out.append(pts[-1])
    return out


def attach_indicator_windows(box, hist, value, as_of, *, vs_avg_unit="pts"):
    """Populate box['windows'] and mirror default (5y) onto top-level display fields."""
    hist = sorted(hist, key=lambda x: x[0])
    first_year = _history_start_label(hist)
    full_span = f"full history since {first_year}"
    windows = {}
    for key, days, avg_lbl, span in WINDOWS:
        pts = _series_in_window(hist, as_of, days)
        if key == "full":
            span_label = full_span
            available = len(pts) >= 2
            unavailable_reason = None
        else:
            span_label = span
            need = parse_obs_date(as_of) - dt.timedelta(days=days)
            earliest = parse_obs_date(hist[0][0]) if hist else need
            if hist and earliest > need + dt.timedelta(days=30):
                available = False
                unavailable_reason = f"history starts {first_year} — not enough for {key.upper()}"
            elif len(pts) < 5:
                available = False
                unavailable_reason = f"too few readings for {key.upper()}"
            else:
                available = True
                unavailable_reason = None

        if not available:
            windows[key] = dict(
                available=False,
                unavailable_reason=unavailable_reason,
                span_label=span_label,
            )
            continue

        vals = [v for _, v in pts]
        pct = _percentile_in(vals, value)
        avg = sum(vals) / len(vals)
        lo, hi = min(vals), max(vals)
        if vs_avg_unit == "pct":
            delta = 100 * (value / avg - 1) if avg else None
        else:
            delta = value - avg
        windows[key] = dict(
            available=True,
            percentile=round(pct, 1) if pct is not None else None,
            context_line=_context_line(pct, span_label),
            avg=round(avg, 4),
            low=round(lo, 4),
            high=round(hi, 4),
            range_label=f"low {_fmt_range_num(lo)} · high {_fmt_range_num(hi)} in window",
            vs_avg=round(delta, 4) if delta is not None else None,
            vs_avg_label=_format_vs_avg(delta, vs_avg_unit, avg_lbl),
            state=state_band(pct),
            sparkline=[{"date": d, "value": round(v, 4)} for d, v in _downsample(pts)],
            span_label=span_label,
        )

    box["windows"] = windows
    box["default_window"] = "5y"
    box["full_history_label"] = f"Full (since {first_year})"
    default = windows.get("5y")
    if not default or not default.get("available"):
        for k in ("10y", "1y", "full"):
            if windows.get(k, {}).get("available"):
                default = windows[k]
                box["default_window"] = k
                break
    if default and default.get("available"):
        box["state"] = default["state"]
        box["context_line"] = default["context_line"]
        box["sparkline"] = default["sparkline"]
        box["window_avg_label"] = default["vs_avg_label"]
        box["window_range_label"] = default["range_label"]
        box["percentile_in_window"] = default["percentile"]
    return box


def vs_avg_unit_for_box(box):
    """Infer comparison delta unit from existing change labels / category."""
    if box.get("id") == "cape_earnings_yield_spread" or " pp" in (box.get("value_display") or ""):
        return "pp"
    if box.get("change_1m_label") and "%" in box["change_1m_label"] and "pp" not in box["change_1m_label"]:
        if box.get("category") in ("oil", "crypto", "commodities"):
            return "pct"
    u = box.get("unit", "")
    if u == "USD" or box.get("value_display", "").startswith("$"):
        return "pct"
    if "%" in (box.get("value_display") or "") and "pp" not in (box.get("value_display") or ""):
        return "pp"
    if box.get("category") == "valuation" and "spread" not in box.get("id", ""):
        return "pts"
    if box.get("category") in ("fear", "fx", "credit"):
        return "pts"
    return "pts"