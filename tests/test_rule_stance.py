"""Rule stance score matches engine.rule_stance_build (site build artefact)."""
import json
import os

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys_path = os.path.join(ROOT, "engine")


@pytest.fixture(scope="module")
def cfg():
    import sys

    sys.path.insert(0, sys_path)
    from config import load_portfolio

    return load_portfolio("open-portfolio")


def test_rule_stance_json_matches_recompute(cfg):
    import sys

    sys.path.insert(0, sys_path)
    from rule_stance_build import compute_rule_stance, pinned_volatility_path

    out_dir = os.path.join(ROOT, "site", "public", "data")
    built = json.load(open(os.path.join(out_dir, "rule_stance.json")))
    vol_path = pinned_volatility_path(cfg)
    assert os.path.isfile(vol_path), f"missing committed pinned volatility: {vol_path}"
    vol = json.load(open(vol_path))
    snap = json.load(open(os.path.join(out_dir, "snapshot.json")))
    ind = json.load(open(os.path.join(out_dir, "indicators.json")))
    fresh = compute_rule_stance(vol, snap, ind, cfg)
    assert fresh["score"] == built["score"]
    assert fresh["stance_label"] == built["stance_label"]
    assert fresh["components"] == built["components"]
    from rulebook_anchors import all_rulebook_slug_ids

    rb = os.path.join(cfg["_dir"], "rulebook.md")
    slugs = all_rulebook_slug_ids(rb)
    for d in fresh["drivers"]:
        href = d.get("rulebook_href") or ""
        if "#" in href:
            sid = href.split("#", 1)[1]
            assert sid in slugs, href


def test_rule_stance_score_bounds(cfg):
    import sys

    sys.path.insert(0, sys_path)
    from rule_stance_build import _fear_points, _label, rulebook_links

    assert _label(-60) == "Taking profit"
    assert _label(0) == "Holding"
    assert _label(55) == "Buying hard"
    rb = rulebook_links(cfg)
    pts, d = _fear_points(26.0, 20.0, rb)
    assert pts == 0.0
    assert "F1 at 28" in d.text
    pts2, _ = _fear_points(29.0, 20.0, rb)
    assert pts2 == 12.0


def test_nav_allocation_bar_sums_to_100():
    out_dir = os.path.join(ROOT, "site", "public", "data")
    data = json.load(open(os.path.join(out_dir, "rule_stance.json")))
    inv = float(data["invested_pct"])
    res = float(data.get("reserve_pct", 100 - inv))
    assert abs(inv + res - 100.0) < 0.15
    deploy = float(data.get("deployable_under_rules_pct", data.get("deployable_cash_pct", 0)))
    assert deploy >= res - 0.01


def test_valuation_brake_halves_tranche_component_when_above_dial(cfg):
    import sys

    sys.path.insert(0, sys_path)
    from rule_stance_build import compute_rule_stance, pinned_volatility_path

    out_dir = os.path.join(ROOT, "site", "public", "data")
    vol = json.load(open(pinned_volatility_path(cfg)))
    snap = json.load(open(os.path.join(out_dir, "snapshot.json")))
    ind = json.load(open(os.path.join(out_dir, "indicators.json")))
    for iid, row in vol["instruments"].items():
        if row.get("last_date"):
            row["last_date"] = "2026-12-14"
    fresh = compute_rule_stance(vol, snap, ind, cfg)
    assert fresh.get("valuation_brake_on")
    assert fresh.get("rules_as_of") >= "2026-12-13"
    assert any("half size" in (d.get("text") or "") for d in fresh.get("drivers") or [])
    assert fresh["components"]["tranches"] < 45.0
    assert len(fresh.get("drop_trigger_holdings") or []) >= 1


def test_rule_stance_parts_and_drivers_recompute(cfg):
    import sys

    sys.path.insert(0, sys_path)
    from rule_stance_build import compute_rule_stance, pinned_volatility_path

    out_dir = os.path.join(ROOT, "site", "public", "data")
    built = json.load(open(os.path.join(out_dir, "rule_stance.json")))
    vol = json.load(open(pinned_volatility_path(cfg)))
    snap = json.load(open(os.path.join(out_dir, "snapshot.json")))
    ind = json.load(open(os.path.join(out_dir, "indicators.json")))
    fresh = compute_rule_stance(vol, snap, ind, cfg)
    c = fresh["components"]
    parts_total = c["fear"] + c["tranches"] + c["trims"] + c["dial"]
    assert parts_total == pytest.approx(c["total_unrounded"], abs=1e-6)
    assert fresh["score"] == max(-100, min(100, round(c["total_unrounded"])))
    assert c["tranches"] == pytest.approx(built["components"]["tranches"], abs=1e-6)

    from rule_stance_build import rulebook_links

    rb = rulebook_links(cfg)
    tranche_hrefs = {rb["tranche"], rb["trend"]}
    tr_from_drivers = sum(
        d["contribution"]
        for d in fresh["drivers"]
        if d.get("rulebook_href") in tranche_hrefs and d["contribution"] > 0
    )
    expected_tr = c.get("tranches_before_cap") or c["tranches"]
    assert tr_from_drivers == pytest.approx(expected_tr, abs=1e-6)
    assert c["tranches"] == pytest.approx(
        c["total_unrounded"] - c["fear"] - c["trims"] - c["dial"], abs=1e-6
    )


def test_market_home_includes_rule_stance_artifact():
    path = os.path.join(ROOT, "site", "public", "data", "rule_stance.json")
    assert os.path.isfile(path)
    data = json.load(open(path))
    assert -100 <= data["score"] <= 100
    assert data.get("method")
    assert len(data.get("drivers") or []) >= 1