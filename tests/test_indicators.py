import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "engine"))

from indicator_math import changes_on_monthly_series, state_band, yoy_from_monthly_levels, levels_by_calendar_month
from indicator_windows import attach_indicator_windows
from indicators import merge_content
from rulebook_anchors import all_rulebook_slug_ids, href_for_subsection


def test_yoy_skips_missing_calendar_month():
    """Regression: missing Oct 2025 must not shift YoY comparison to 11 rows back."""
    by_month = {f"2023-{m:02d}": 99.0 for m in range(1, 13)}
    by_month.update({f"2024-{m:02d}": 100.0 for m in range(1, 13)})
    by_month.update({f"2025-{m:02d}": 101.0 for m in range(1, 10)})  # through Sep, no Oct
    by_month["2025-11"] = 102.0
    yoy = yoy_from_monthly_levels(by_month)
    assert any(d == "2025-11" for d, _ in yoy)
    nov_yoy = next(v for d, v in yoy if d == "2025-11")
    assert abs(nov_yoy - 2.0) < 0.02  # 102 vs 100 in Nov 2024, not a mis-indexed row
    assert not any(d == "2025-10" for d, _ in yoy)
    ch_m, ch_y, _ = changes_on_monthly_series(yoy, "2025-11")
    assert ch_m is None  # October 2025 YoY absent → no 1-month change
    assert ch_y is not None


def test_window_stats_percentile_and_avg():
    hist = [(f"2020-01-{d:02d}", float(d)) for d in range(1, 29)]
    hist += [(f"2020-02-{d:02d}", 50.0 + d) for d in range(1, 29)]
    box = {"id": "test", "value": 75.0, "value_display": "75", "category": "fear"}
    attach_indicator_windows(box, hist, 75.0, "2020-02-28", vs_avg_unit="pts")
    assert not box["windows"]["1y"]["available"]
    w = box["windows"]["full"]
    assert w["available"]
    assert 0 <= w["percentile"] <= 100
    assert w["vs_avg_label"]
    assert w["low"] <= w["avg"] <= w["high"]
    assert w["state"] in ("low", "typical", "high")
    assert len(w["sparkline"]) >= 1


def test_indicators_json_schema():
    path = os.path.join(HERE, "site", "public", "data", "indicators.json")
    data = json.load(open(path))
    assert data["indicators"], "pinned indicators.json must list at least one series"
    assert data.get("groups"), "indicators.json must list groups"
    fg = data.get("fear_greed")
    assert fg and fg.get("composite") is not None, "fear_greed gauge required in pinned JSON"
    assert fg.get("components"), "fear_greed components required"
    assert not fg.get("feeds_rules")
    n12 = data.get("next_12_months")
    assert n12 and n12.get("baseline"), "next_12_months base rates required in pinned JSON"
    assert not n12.get("feeds_rules")
    ol = data.get("outlook")
    assert ol and ol.get("horizons"), "outlook required in pinned JSON"
    assert ol.get("feeds_rules") is False
    assert ol.get("rulebook_version") == "2.2"
    for key in ("six_twelve_months", "one_to_three_years", "five_to_ten_years"):
        h = ol["horizons"][key]
        assert set(h["tally"].keys()) == {"supportive", "neutral", "headwind"}
        assert h.get("conclusion")
    assert len(ol.get("scenarios", [])) == 3
    ids = {b["id"] for b in data["indicators"]}
    for need in ("nfci", "t10y3m_spread", "rsp_spy_relative", "xly_xlp_relative", "sahm"):
        assert need in ids, f"missing indicator {need}"
    spark_dir = os.path.join(HERE, "site", "public", "data", "indicators", "sparklines")
    assert os.path.isdir(spark_dir), "sparklines directory missing"
    rb = os.path.join(HERE, "portfolios", "open-portfolio", "rulebook.md")
    slugs = all_rulebook_slug_ids(rb)
    required = {
        "id",
        "name",
        "value_display",
        "as_of",
        "source_name",
        "source_url",
        "source_provider",
        "tagline",
        "read_more_href",
        "read_more",
        "state",
        "history_since",
        "windows",
        "default_window",
    }
    for box in data["indicators"]:
        missing = required - set(box.keys())
        assert not missing, f"{box['id']} missing {missing}"
        assert box["read_more_href"] == f"/indicators/{box['id']}/"
        assert box["state"] in ("low", "typical", "high")
        assert set(box["windows"].keys()) == {"1y", "5y", "10y", "full"}
        assert box.get("group_id")
        assert box.get("region")
        assert box.get("sparklines_url")
        assert "sparkline" not in (box.get("windows") or {}).get("5y", {})
        dw = box.get("default_window", "5y")
        assert box["windows"][dw].get("available")
        href = box.get("rulebook_href")
        if href:
            assert href.split("#", 1)[1] in slugs, href
        rm = box["read_more"]
        for key in ("measure", "how_to_read", "history", "limits", "portfolio"):
            assert rm.get(key), f"{box['id']} read_more.{key}"
        assert "Historical context depends on the series" not in (rm.get("history") or "")
        if box["id"] == "us_cpi_yoy":
            assert box["change_1y_label"] and "1 yr:" in box["change_1y_label"] and "pp" in box["change_1y_label"]
    feeds = [b["id"] for b in data["indicators"] if b.get("feeds_rules")]
    assert set(feeds) == {"cape", "vix"}
    vix = next(b for b in data["indicators"] if b["id"] == "vix")
    assert vix["rulebook_href"].startswith("/rulebook/#")
    assert vix["rulebook_href"].endswith(href_for_subsection(rb, "fear tranche").split("#", 1)[1])


def test_merge_content_attaches_yaml():
    cfg = os.path.join(HERE, "portfolios", "open-portfolio")
    data = {"indicators": [{"id": "cape", "name": "CAPE"}]}
    out = merge_content(data, cfg)
    assert out["indicators"][0]["tagline"]
    assert out["indicators"][0]["read_more"]["measure"]


def test_provenance_metadata_only():
    path = os.path.join(HERE, "portfolios", "open-portfolio", "data", "indicators_provenance.json")
    raw = open(path).read()
    prov = json.loads(raw)
    assert len(raw) < 200_000, "provenance file should not embed full series"
    for _iid, meta in prov.get("series", {}).items():
        assert not isinstance(meta, list)


def test_outlook_vix_stance_vs_baseline():
    path = os.path.join(HERE, "site", "public", "data", "indicators.json")
    data = json.load(open(path))
    ol = data.get("outlook") or {}
    rows = (ol.get("horizons") or {}).get("six_twelve_months", {}).get("tally", {})
    all_rows = rows.get("supportive", []) + rows.get("neutral", []) + rows.get("headwind", [])
    vix = next((r for r in all_rows if r.get("id") == "vix"), None)
    n12 = data.get("next_12_months") or {}
    bl = n12.get("baseline", {}).get("twelve_month") or {}
    cond = next(c for c in n12.get("conditions") or [] if c.get("id") == "vix")
    st = cond.get("twelve_month") or {}
    if st.get("n", 0) >= 10 and bl:
        assert vix is not None
        if st["pct_positive"] < bl["pct_positive"] and st["p10"] < bl["p10"]:
            assert vix["stance"] == "headwind"


def test_percentile_bands():
    series = [(f"2020-01-{i:02d}", float(i)) for i in range(1, 101)]
    from indicator_math import percentile_in_history

    pct, since = percentile_in_history(series, 50.0)
    assert 40 < pct < 60
    assert state_band(pct) in ("low", "typical", "high")