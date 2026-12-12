import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "engine"))

from indicators import merge_content, percentile_since_1990, state_band


def test_indicators_json_schema():
    path = os.path.join(HERE, "site", "public", "data", "indicators.json")
    data = json.load(open(path))
    assert data["indicators"], "pinned indicators.json must list at least one series"
    required = {
        "id",
        "name",
        "value_display",
        "as_of",
        "source_name",
        "source_url",
        "tagline",
        "read_more_href",
        "read_more",
        "state",
    }
    for box in data["indicators"]:
        missing = required - set(box.keys())
        assert not missing, f"{box['id']} missing {missing}"
        assert box["read_more_href"] == f"/indicators/#{box['id']}"
        rm = box["read_more"]
        for key in ("measure", "how_to_read", "history", "limits", "portfolio"):
            assert rm.get(key), f"{box['id']} read_more.{key}"
    feeds = [b["id"] for b in data["indicators"] if b.get("feeds_rules")]
    assert set(feeds) == {"cape", "vix"}


def test_merge_content_attaches_yaml():
    cfg = os.path.join(HERE, "portfolios", "open-portfolio")
    data = {"indicators": [{"id": "cape", "name": "CAPE"}]}
    out = merge_content(data, cfg)
    assert out["indicators"][0]["tagline"]
    assert out["indicators"][0]["read_more"]["measure"]


def test_percentile_bands():
    series = [(f"2020-01-{i:02d}", float(i)) for i in range(1, 101)]
    p = percentile_since_1990(series, 50.0)
    assert 40 < p < 60
    assert state_band(p) in ("calm", "normal", "stretched")