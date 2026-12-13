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