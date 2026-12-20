"""Past 'expensive band' episodes (≥80th expanding percentile) — descriptive only."""
from __future__ import annotations

from cheap_episodes import (
    MERGE_GAP_MONTHS,
    MIN_EPISODE_MONTHS,
    MIN_POINTS_MEANINGFUL,
    _months_between,
    _normalize_series,
    expanding_percentile_at_each_point,
)
from indicator_math import add_months

EXPENSIVE_PERCENTILE_MIN = 80.0
FORWARD_HORIZON_MONTHS = 12


def _value_after_calendar_months(series: list[tuple[str, float]], start_idx: int, months: int) -> float | None:
    d0 = series[start_idx][0]
    target = add_months(d0, months)
    for j in range(start_idx + 1, len(series)):
        if series[j][0] >= target:
            return float(series[j][1])
    return None


def compute_expensive_episodes(
    points: list[dict],
    *,
    expensive_min_percentile: float = EXPENSIVE_PERCENTILE_MIN,
    min_points: int = MIN_POINTS_MEANINGFUL,
    forward_months: int = FORWARD_HORIZON_MONTHS,
) -> dict:
    series = _normalize_series(points)
    if len(series) < min_points:
        return {
            "available": False,
            "reason": f"Series has {len(series)} points; need at least {min_points} for episode stats.",
        }

    pcts = expanding_percentile_at_each_point(series)
    in_exp = [p >= expensive_min_percentile for p in pcts]

    segs: list[tuple[int, int]] = []
    i = 0
    while i < len(in_exp):
        if not in_exp[i]:
            i += 1
            continue
        start = i
        while i < len(in_exp) and in_exp[i]:
            i += 1
        segs.append((start, i - 1))

    merged: list[tuple[int, int]] = []
    for start, end in segs:
        if merged:
            p0, p1 = merged[-1]
            gap_start = add_months(series[p1][0], 1)
            gap_end = add_months(series[start][0], -1)
            gap_len = _months_between(gap_start, gap_end) if gap_start <= gap_end else 0
            if gap_len < MERGE_GAP_MONTHS:
                merged[-1] = (p0, end)
                continue
        merged.append((start, end))

    episodes: list[dict] = []
    forward_returns: list[float] = []
    for start, end in merged:
        d0, v0 = series[start]
        d1 = series[end][0]
        dur = _months_between(d0, d1)
        if dur < MIN_EPISODE_MONTHS:
            continue
        fwd: float | None = None
        v1 = _value_after_calendar_months(series, start, forward_months)
        if v0 and v1 is not None:
            fwd = round(100.0 * (float(v1) / float(v0) - 1.0), 2)
            forward_returns.append(fwd)
        episodes.append(
            dict(
                start=d0,
                end=d1,
                duration_months=dur,
                forward_change_pct_at_12m_from_start=fwd,
            )
        )

    if not episodes:
        return {
            "available": True,
            "expensive_band_min_percentile": expensive_min_percentile,
            "episode_count": 0,
            "longest_duration_months": 0,
            "median_duration_months": 0,
            "median_forward_change_pct_12m": None,
            "note": "No past episodes in the expensive band for this series (expanding percentile).",
        }

    durations = sorted(e["duration_months"] for e in episodes)
    mid = len(durations) // 2
    median_d = durations[mid] if len(durations) % 2 else (durations[mid - 1] + durations[mid]) // 2
    med_fwd = None
    if forward_returns:
        forward_returns.sort()
        mi = len(forward_returns) // 2
        med_fwd = (
            forward_returns[mi]
            if len(forward_returns) % 2
            else round((forward_returns[mi - 1] + forward_returns[mi]) / 2, 2)
        )

    return {
        "available": True,
        "expensive_band_min_percentile": expensive_min_percentile,
        "episode_count": len(episodes),
        "longest_duration_months": max(durations),
        "median_duration_months": int(median_d),
        "median_forward_change_pct_12m": med_fwd,
        "episode_rule": (
            f"Monthly expanding percentile ≥ {expensive_min_percentile}%; gaps under {MERGE_GAP_MONTHS} months merged; "
            f"episodes shorter than {MIN_EPISODE_MONTHS} months dropped. "
            f"Forward change = level {forward_months} months after episode start vs first expensive month (same unit as series)."
        ),
        "note": (
            "Expensive band uses the same expanding-window percentile method as the cheap episodes. "
            "Forward stats are descriptive only — not a forecast."
        ),
    }


def expensive_episodes_compact(ep: dict) -> str | None:
    if not ep.get("available"):
        return None
    if ep.get("episode_count", 0) == 0:
        return "No past expensive-band episodes in pinned history"
    parts = [
        f"Stayed expensive up to {ep['longest_duration_months']} mo (median {ep['median_duration_months']} mo, "
        f"{ep['episode_count']} episode{'s' if ep['episode_count'] != 1 else ''})"
    ]
    if ep.get("median_forward_change_pct_12m") is not None:
        parts.append(f"median 12m level change from episode start {ep['median_forward_change_pct_12m']:+.1f}%")
    return "; ".join(parts)