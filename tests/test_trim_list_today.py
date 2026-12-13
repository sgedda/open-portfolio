"""Trim list artefact matches rulebook trim logic and rule stance trims component."""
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


@pytest.fixture(scope="module")
def built():
    out = os.path.join(ROOT, "site", "public", "data")
    return {
        "trim": json.load(open(os.path.join(out, "trim_list_today.json"))),
        "stance": json.load(open(os.path.join(out, "rule_stance.json"))),
        "snap": json.load(open(os.path.join(out, "snapshot.json"))),
    }


def test_trim_list_recompute_matches_committed(cfg, built):
    import sys

    sys.path.insert(0, sys_path)
    from trim_list_build import compute_trim_list

    fresh = compute_trim_list(built["snap"], cfg, built["stance"])
    assert fresh["rows"] == built["trim"]["rows"]
    assert fresh["trim_now"] == built["trim"]["trim_now"]


def test_no_trim_now_when_stance_trims_zero(built):
    trims = float(built["stance"]["components"]["trims"])
    assert trims == 0.0
    assert built["trim"]["empty"] is True
    assert len(built["trim"]["trim_now"]) == 0


def test_stance_trim_points_match_snapshot(cfg, built):
    import sys

    sys.path.insert(0, sys_path)
    from rule_stance_build import _trim_points, rulebook_links

    rb = rulebook_links(cfg)
    total = 0.0
    positions = {p["instrument_id"]: p for p in built["snap"]["positions"]}
    for pid, pos in positions.items():
        if pos.get("row_type") == "RESERVE":
            continue
        w = float(pos.get("weight_pct") or 0)
        cap = float(pos.get("cap_pct") or 0)
        pts, _ = _trim_points(pid, w, cap, rb)
        total += pts
    total = max(total, -45.0)
    assert total == built["stance"]["components"]["trims"]


def test_trim_rows_sorted_by_distance(built):
    rows = built["trim"]["rows"]
    dists = [r["distance_pp"] for r in rows]
    assert dists == sorted(dists)


def test_closest_holdings_when_empty(built):
    assert built["trim"]["empty"]
    assert len(built["trim"]["closest_holdings"]) == 3


def test_rebalance_rows_never_trim_now(built):
    for r in built["trim"]["rows"]:
        if r["rule_id"] == "rebalance":
            assert r["status_key"] != "trim_now"


def test_trim_closest_uses_base_weights(cfg, built):
    import sys

    sys.path.insert(0, sys_path)
    from ledger_base_weights import base_weights_map

    positions = {p["instrument_id"]: p for p in built["snap"]["positions"]}
    base = base_weights_map(cfg, positions)
    closest = {r["instrument_id"]: r for r in built["trim"]["closest_holdings"]}
    if "SGLD" in closest:
        assert abs(closest["SGLD"]["current_pct"] - round(base["SGLD"], 1)) < 0.15
    if "BTCW" in closest:
        assert abs(closest["BTCW"]["current_pct"] - round(base["BTCW"], 1)) < 0.15


def test_thesis_watch_has_all_themes(cfg, built):
    themes = {u["theme"] for u in cfg["universe"] if u.get("theme")}
    got = {t["theme"] for t in built["trim"]["thesis_watch"]}
    assert got == themes