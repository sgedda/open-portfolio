"""Cheap-band episode statistics (expanding percentile, no invented data)."""
import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "engine"))

from cheap_episodes import compute_cheap_episodes, expanding_percentile_at_each_point


def test_expanding_percentile_monotone_end():
    series = [("2020-01", 10.0), ("2020-02", 20.0), ("2020-03", 10.0)]
    p = expanding_percentile_at_each_point(series)
    assert p[0] == 100.0
    assert p[1] == 100.0
    assert p[2] < 100.0


def test_episodes_count_and_duration():
    # Construct: cheap (low values) Jan-Mar, then high, then cheap again
    pts = []
    for ym, v in [
        ("2000-01", 1.0),
        ("2000-02", 1.0),
        ("2000-03", 1.0),
        ("2000-04", 100.0),
        ("2000-05", 100.0),
        ("2000-06", 1.0),
        ("2000-07", 1.0),
    ]:
        pts.append({"date": ym, "value": v})
    # pad to min points
    for i in range(30):
        pts.insert(0, {"date": f"1997-{i+1:02d}", "value": 50.0})
    r = compute_cheap_episodes(pts, min_points=36)
    assert r["available"]
    assert r["episode_count"] >= 1
    assert r["longest_duration_months"] >= 2


def test_too_short_series():
    pts = [{"date": f"2024-{m:02d}", "value": float(m)} for m in range(1, 13)]
    r = compute_cheap_episodes(pts)
    assert r["available"] is False


def test_cheap_vs_history_items_have_episode_block():
    import json

    path = os.path.join(ROOT, "site", "public", "data", "cheap_vs_history.json")
    d = json.load(open(path))
    for it in d["items"]:
        assert "cheap_episodes" in it