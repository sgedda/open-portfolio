"""Expensive vs history — mirrors cheap_vs_history tests (≥80th percentile, sort desc)."""
import json
import os

ROOT = os.path.join(os.path.dirname(__file__), "..")
EXP = os.path.join(ROOT, "site", "public", "data", "expensive_vs_history.json")
CHEAP = os.path.join(ROOT, "site", "public", "data", "cheap_vs_history.json")

EXPECTED_EXPENSIVE = {
    "us-buffett": 99.7,
    "gold-nominal": 98.4,
    "us-shiller-cape": 97.8,
    "us-trailing-pe": 92.8,
    "brent-oil": 92.0,
    "gold-silver": 87.9,
    "wti-oil": 87.8,
}

EXPECTED_EPISODE_STATS = {
    "us-buffett": (11, 178, 28),
    "gold-nominal": (6, 299, 21),
    "us-shiller-cape": (16, 201, 17),
    "us-trailing-pe": (24, 151, 19),
    "brent-oil": (9, 164, 24),
    "gold-silver": (13, 167, 15),
    "wti-oil": (6, 147, 11),
}

EXPECTED_MEDIAN_FORWARD_12M = {
    "us-buffett": 4.1,
    "gold-nominal": 0.3,
    "us-shiller-cape": 7.5,
    "us-trailing-pe": 5.6,
    "brent-oil": 6.3,
    "gold-silver": 5.2,
    "wti-oil": -3.6,
}


def test_expensive_json_present():
    assert os.path.isfile(EXP)
    d = json.load(open(EXP))
    assert d.get("items")
    assert d.get("disclaimer")
    assert d.get("section_explainer", {}).get("rules_no_sell")


def test_expensive_percentiles_at_or_above_80():
    d = json.load(open(EXP))
    for it in d["items"]:
        assert it["percentile"] >= 80


def test_expensive_sort_most_expensive_first():
    d = json.load(open(EXP))
    pcts = [it["percentile"] for it in d["items"]]
    assert pcts == sorted(pcts, reverse=True)


def test_expected_dashboard_percentiles():
    d = json.load(open(EXP))
    by_id = {it["id"]: it["percentile"] for it in d["items"]}
    for iid, exp in EXPECTED_EXPENSIVE.items():
        assert iid in by_id, iid
        assert by_id[iid] == exp, f"{iid} got {by_id[iid]}"


def test_expensive_items_are_subset_of_cheap_build():
    cheap = json.load(open(CHEAP))
    exp = json.load(open(EXP))
    cheap_by = {it["id"]: it["percentile"] for it in cheap["items"]}
    for it in exp["items"]:
        assert it["percentile"] == cheap_by[it["id"]]
        assert it["percentile"] >= 80


def test_expensive_episodes_on_each_item():
    d = json.load(open(EXP))
    for it in d["items"]:
        ep = it.get("expensive_episodes")
        assert ep is not None
        assert "available" in ep


def test_gold_portfolio_flags_sgld_and_copx_rules_adding():
    d = json.load(open(EXP))
    gold = next(it for it in d["items"] if it["id"] == "gold-nominal")
    assert "SGLD" in (gold.get("portfolio_exposure") or {}).get("holdings", [])
    buy = json.load(open(os.path.join(ROOT, "site", "public", "data", "buy_list_today.json")))
    if any(r["instrument_id"] == "COPX" and r["status_key"] == "ready" for r in buy["rows"]):
        assert "COPX" not in gold["portfolio_exposure"]["holdings"]
    exp_sgld = next((it for it in d["items"] if it["id"] == "gold-nominal"), None)
    assert exp_sgld is not None


def test_expensive_episode_stats_use_full_history():
    d = json.load(open(EXP))
    for it in d["items"]:
        iid = it["id"]
        if iid not in EXPECTED_EPISODE_STATS:
            continue
        ep = it["expensive_episodes"]
        assert ep.get("available")
        cnt, longest, median = EXPECTED_EPISODE_STATS[iid]
        assert ep["episode_count"] == cnt, iid
        assert ep["longest_duration_months"] == longest, iid
        assert ep["median_duration_months"] == median, iid
        fwd = ep.get("median_forward_change_pct_12m")
        exp_fwd = EXPECTED_MEDIAN_FORWARD_12M[iid]
        assert fwd is not None
        assert abs(fwd - exp_fwd) < 0.2, (iid, fwd, exp_fwd)


def test_expensive_episodes_not_from_downsampled_chart():
    import sys

    sys.path.insert(0, os.path.join(ROOT, "engine"))
    from config import load_portfolio
    from cheap_indicator_history import chart_points_from_history, episode_points_for_indicator
    from expensive_episodes import compute_expensive_episodes

    cfg = load_portfolio("open-portfolio")
    full = episode_points_for_indicator(cfg, "us-buffett", "buffett_indicator")
    chart = chart_points_from_history(full)
    assert len(chart) < len(full)
    ep_full = compute_expensive_episodes(full)
    ep_chart = compute_expensive_episodes(chart)
    assert ep_full["episode_count"] == 11
    assert ep_chart["episode_count"] != ep_full["episode_count"]


def test_recompute_matches_committed():
    import sys

    sys.path.insert(0, os.path.join(ROOT, "engine"))
    from config import load_portfolio
    from expensive_vs_history_build import build_expensive_vs_history

    cfg = load_portfolio("open-portfolio")
    cheap = json.load(open(CHEAP))
    out_dir = os.path.join(ROOT, "site", "public", "data")
    fresh = build_expensive_vs_history(cheap, cfg, out_dir)
    built = json.load(open(EXP))
    assert [it["id"] for it in fresh["items"]] == [it["id"] for it in built["items"]]
    assert fresh["items"] == built["items"]