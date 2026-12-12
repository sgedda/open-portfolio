import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "engine"))

from indicator_frequency import attach_changes_for_box
from datetime import timedelta

from indicator_math import parse_obs_date, calendar_offset, value_on_or_before


def _daily_hist(start, end, base=100.0, step=0.1):
    d = parse_obs_date(start)
    end_d = parse_obs_date(end)
    out = []
    v = base
    while d <= end_d:
        out.append((d.isoformat(), round(v, 4)))
        v += step
        d += timedelta(days=1)
    return out


def test_daily_series_uses_calendar_month_not_month_end_buckets():
    """Regression: daily FRED series must not use month-aggregated YoY deltas."""
    hist = _daily_hist("2024-01-01", "2026-12-10", base=20.0, step=0.02)
    box = dict(
        id="vix_fixture",
        frequency_label="Daily",
        change_frequency=None,
        value=hist[-1][1],
        as_of=hist[-1][0],
    )
    attach_changes_for_box(box, hist, box["as_of"], unit="pts")
    assert box["change_1m_label"]
    assert "1 mo:" in box["change_1m_label"]
    _, v0 = hist[-1]
    # calendar 1 month before last date
    _, v1 = value_on_or_before(hist, calendar_offset(parse_obs_date(box["as_of"]), months=-1))
    expected = round(v0 - v1, 2)
    assert abs(float(box["change_1m_label"].split(":")[1].strip().split()[0]) - expected) < 0.05