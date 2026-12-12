"""Past 'cheap band' episodes from an item's own historical series (descriptive, not forecast)."""
from __future__ import annotations

from indicator_math import add_months, month_key

CHEAP_PERCENTILE_MAX = 20.0  # at or below = cheap band (same as ~bottom quintile)
MIN_POINTS_MEANINGFUL = 36  # ~3 years of monthly data
MIN_EPISODE_MONTHS = 3  # drop isolated blips shorter than this
MERGE_GAP_MONTHS = 3  # re-entering cheap within this gap merges episodes


def expanding_percentile_at_each_point(series: list[tuple[str, float]]) -> list[float]:
    """For each i, percentile of value[i] within values[0..i] (inclusive)."""
    out: list[float] = []
    hist: list[float] = []
    for _, v in series:
        hist.append(float(v))
        out.append(100.0 * sum(1 for x in hist if x <= float(v)) / len(hist))
    return out


def _months_between(ym_start: str, ym_end: str) -> int:
    """Inclusive span in calendar months between YYYY-MM dates."""
    y0, m0 = int(ym_start[:4]), int(ym_start[5:7])
    y1, m1 = int(ym_end[:4]), int(ym_end[5:7])
    return (y1 - y0) * 12 + (m1 - m0) + 1


def _normalize_series(points: list[dict]) -> list[tuple[str, float]]:
    rows = [(month_key(p["date"]), float(p["value"])) for p in points if p.get("value") is not None]
    rows.sort(key=lambda x: x[0])
    dedup: dict[str, float] = {}
    for d, v in rows:
        dedup[d] = v
    return sorted(dedup.items())


def compute_cheap_episodes(
    points: list[dict],
    *,
    cheap_max_percentile: float = CHEAP_PERCENTILE_MAX,
    min_points: int = MIN_POINTS_MEANINGFUL,
) -> dict:
    series = _normalize_series(points)
    if len(series) < min_points:
        return {
            "available": False,
            "reason": f"Series has {len(series)} points; need at least {min_points} for episode stats.",
        }

    pcts = expanding_percentile_at_each_point(series)
    in_cheap = [p <= cheap_max_percentile for p in pcts]

    segs: list[tuple[int, int]] = []
    i = 0
    while i < len(in_cheap):
        if not in_cheap[i]:
            i += 1
            continue
        start = i
        while i < len(in_cheap) and in_cheap[i]:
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
    for start, end in merged:
        d0, v0 = series[start]
        segment = series[start : end + 1]
        v_min = min(v for _, v in segment)
        worst_pct = 100.0 * (v_min - v0) / v0 if v0 else 0.0
        d1 = series[end][0]
        dur = _months_between(d0, d1)
        if dur < MIN_EPISODE_MONTHS:
            continue
        episodes.append(
            {
                "start": d0,
                "end": d1,
                "duration_months": dur,
                "worst_further_change_pct": round(worst_pct, 2),
            }
        )

    if not episodes:
        return {
            "available": True,
            "cheap_band_max_percentile": cheap_max_percentile,
            "episode_count": 0,
            "longest_duration_months": 0,
            "median_duration_months": 0,
            "worst_further_change_pct_across_episodes": None,
            "note": "No past episodes in the cheap band for this series (expanding percentile).",
        }

    durations = [e["duration_months"] for e in episodes]
    durations.sort()
    mid = len(durations) // 2
    median_d = durations[mid] if len(durations) % 2 else (durations[mid - 1] + durations[mid]) // 2
    worst_all = min(e["worst_further_change_pct"] for e in episodes)

    return {
        "available": True,
        "cheap_band_max_percentile": cheap_max_percentile,
        "episode_count": len(episodes),
        "longest_duration_months": max(durations),
        "median_duration_months": int(median_d),
        "worst_further_change_pct_across_episodes": worst_all,
        "episode_rule": (
            f"Monthly expanding percentile ≤ {cheap_max_percentile}%; gaps under {MERGE_GAP_MONTHS} months merged; "
            f"episodes shorter than {MIN_EPISODE_MONTHS} months dropped."
        ),
        "note": (
            "Cheap band = expanding-window percentile at or below "
            f"{cheap_max_percentile:g}. "
            "Worst further change is the largest % move deeper into cheap from first month of each episode "
            "(negative = valuation fell further while still cheap)."
        ),
    }