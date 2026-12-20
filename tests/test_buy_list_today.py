"""Buy list today artefact: caps, brake halving, ledger statuses (pinned data only)."""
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
def built_buy_list():
    path = os.path.join(ROOT, "site", "public", "data", "buy_list_today.json")
    assert os.path.isfile(path), "run build_site_data with OP_SKIP_FETCH=1"
    return json.load(open(path))


def test_buy_list_recompute_matches_committed(cfg, built_buy_list):
    import sys

    sys.path.insert(0, sys_path)
    from buy_list_build import compute_buy_list
    from rule_stance_build import pinned_volatility_path

    out_dir = os.path.join(ROOT, "site", "public", "data")
    vol = json.load(open(pinned_volatility_path(cfg)))
    snap = json.load(open(os.path.join(out_dir, "snapshot.json")))
    ind = json.load(open(os.path.join(out_dir, "indicators.json")))
    stance = json.load(open(os.path.join(out_dir, "rule_stance.json")))
    fresh = compute_buy_list(vol, snap, ind, cfg, stance)
    assert fresh["rows"] == built_buy_list["rows"]
    assert fresh["ledger_gaps"] == built_buy_list["ledger_gaps"]


def test_done_rows_have_ledger_trades(built_buy_list):
    for r in built_buy_list["rows"]:
        if r["status_key"] == "done":
            assert r.get("trade"), f"{r['instrument_id']} {r['tranche']} marked done without trade"
            assert r["trade"]["trade_id"].startswith("T-")


def test_valuation_brake_halves_drop_sizes(cfg, built_buy_list):
    import sys

    sys.path.insert(0, sys_path)
    from buy_list_build import compute_buy_list
    from rule_stance_build import pinned_volatility_path

    out_dir = os.path.join(ROOT, "site", "public", "data")
    vol = json.load(open(pinned_volatility_path(cfg)))
    snap = json.load(open(os.path.join(out_dir, "snapshot.json")))
    ind = json.load(open(os.path.join(out_dir, "indicators.json")))
    stance = json.load(open(os.path.join(out_dir, "rule_stance.json")))
    for iid, row in vol["instruments"].items():
        if row.get("last_date"):
            row["last_date"] = "2026-12-14"
    fresh = compute_buy_list(vol, snap, ind, cfg, stance)
    assert fresh["valuation_brake_on"] is True
    positions = {p["instrument_id"]: p for p in snap["positions"]}
    ready = [r for r in fresh["rows"] if r["status_key"] == "ready" and not r["tranche"].startswith("F")]
    assert ready, "need a ready drop row under brake"
    for r in ready:
        tgt = float(positions[r["instrument_id"]]["target_weight_pct"])
        tranche_frac = {"T1": 0.15, "T2": 0.20, "T3": 0.25}[r["tranche"]]
        expected_pct_target = tranche_frac * 0.5 * 100
        assert abs(r["planned_pct_of_target"] - expected_pct_target) < 0.01
        assert r["half_size_applied"] is True


def test_done_rows_never_half_size_label(built_buy_list):
    for r in built_buy_list["rows"]:
        if r["status_key"] == "done":
            assert r["half_size_applied"] is False
            assert not r.get("half_size_note")
            assert r.get("executed_sek") == r["planned_sek"]


def test_launch_day_executed_amounts(built_buy_list):
    expected = {"NUKL": 2998, "SGLD": 14991, "VPN": 2249, "VVSM": 9744}
    for r in built_buy_list["rows"]:
        if r["status_key"] != "done":
            continue
        exp = expected.get(r["instrument_id"])
        if exp is None:
            continue
        assert r["executed_sek"] == exp, r["instrument_id"]


def test_nav_rounding_uses_unrounded_pct_before_multiply(cfg):
    import sys

    sys.path.insert(0, sys_path)
    from buy_list_build import compute_buy_list
    from rule_stance_build import pinned_volatility_path

    out_dir = os.path.join(ROOT, "site", "public", "data")
    vol = json.load(open(pinned_volatility_path(cfg)))
    snap = json.load(open(os.path.join(out_dir, "snapshot.json")))
    ind = json.load(open(os.path.join(out_dir, "indicators.json")))
    for iid, row in vol["instruments"].items():
        if row.get("last_date"):
            row["last_date"] = "2026-12-14"
    fresh = compute_buy_list(vol, snap, ind, cfg, None)
    nav = fresh["nav_sek"]
    by_id = {r["instrument_id"]: r for r in fresh["rows"] if r["tranche"] == "T1" and r["status_key"] == "ready"}
    vpn = by_id.get("VPN")
    vvsm = by_id.get("VVSM")
    if vpn:
        pos = {p["instrument_id"]: p for p in snap["positions"]}["VPN"]
        tgt = float(pos["target_weight_pct"])
        pct = tgt * 0.15 * 0.5
        assert vpn["planned_sek"] == round(nav * pct / 100.0, 0)
        assert vpn["planned_sek"] == 1124
    if vvsm:
        pos = {p["instrument_id"]: p for p in snap["positions"]}["VVSM"]
        tgt = float(pos["target_weight_pct"])
        pct = tgt * 0.15 * 0.5
        assert vvsm["planned_sek"] == round(nav * pct / 100.0, 0)
        assert vvsm["planned_sek"] == 4871


def test_planned_sek_consistent_with_nav_and_pct(built_buy_list):
    nav = float(built_buy_list["nav_sek"])
    for r in built_buy_list["rows"]:
        if r["status_key"] == "done":
            assert r["planned_sek"] == r.get("executed_sek")
            continue
        expect = round(nav * float(r["planned_pct_nav"]) / 100.0, 0)
        assert r["planned_sek"] == expect, r["instrument_id"]


def test_cap_clamp_does_not_exceed_headroom(built_buy_list):
    for r in built_buy_list["rows"]:
        unclamped = r.get("planned_pct_nav_unclamped", r["planned_pct_nav"])
        assert r["planned_pct_nav"] <= unclamped + 1e-9
        if r["position_cap_headroom_pp"] is not None:
            assert r["planned_pct_nav"] <= r["position_cap_headroom_pp"] + 0.01


def test_funding_totals_for_ready(built_buy_list):
    ready_sum = sum(r["planned_sek"] for r in built_buy_list["rows"] if r["status_key"] == "ready")
    f = built_buy_list["funding"]
    assert f["planned_deploy_sek"] == round(ready_sum, 0)
    assert f["remaining_reserve_sek"] == round(max(0, f["reserve_sek"] - ready_sum), 0)


def test_stance_and_buy_list_agree_on_brake_and_copx(cfg):
    import sys

    sys.path.insert(0, sys_path)
    from buy_list_build import compute_buy_list
    from rule_stance_build import compute_rule_stance, pinned_volatility_path

    out_dir = os.path.join(ROOT, "site", "public", "data")
    vol = json.load(open(pinned_volatility_path(cfg)))
    snap = json.load(open(os.path.join(out_dir, "snapshot.json")))
    ind = json.load(open(os.path.join(out_dir, "indicators.json")))
    for iid, row in vol["instruments"].items():
        if row.get("last_date"):
            row["last_date"] = "2026-12-14"
    stance = compute_rule_stance(vol, snap, ind, cfg)
    buy = compute_buy_list(vol, snap, ind, cfg, stance)
    assert stance["valuation_brake_on"] == buy["valuation_brake_on"]
    assert stance["rules_as_of"] == buy["rules_as_of"]
    copx = next(r for r in buy["rows"] if r["instrument_id"] == "COPX" and r["status_key"] == "ready")
    assert copx["half_size_applied"] is stance["valuation_brake_on"]
    tgt = float({p["instrument_id"]: p for p in snap["positions"]}["COPX"]["target_weight_pct"])
    mult = 0.5 if buy["valuation_brake_on"] else 1.0
    assert copx["planned_sek"] == round(buy["nav_sek"] * tgt * 0.15 * mult / 100.0, 0)


def test_copx_due_since_first_post_launch_trigger(cfg):
    """COPX launch close was above T1; first post-launch close meeting T1 is in pinned prices_4COP.DE.csv."""
    import sys

    sys.path.insert(0, sys_path)
    from drop_due_dates import portfolio_drop_due_since, load_drop_cross_dates

    vol = json.load(
        open(os.path.join(ROOT, "portfolios", "open-portfolio", "data", "volatility.json"))
    )
    copx = vol["instruments"]["COPX"]
    cross = load_drop_cross_dates(cfg)
    due, first = portfolio_drop_due_since(cfg, "COPX", "T1", copx, cross, price_as_of="2026-12-11")
    assert due == "2026-12-10"
    assert first == "2026-11-18"


def test_copx_due_since_in_buy_list(built_buy_list):
    copx = next(
        r for r in built_buy_list["rows"] if r["instrument_id"] == "COPX" and r["tranche"] == "T1"
    )
    assert copx["due_since"] == "2026-12-10"
    assert "2026-11-18" in (copx.get("ledger_gap_note") or "")


def test_due_since_not_shared_across_all_rows(built_buy_list):
    """Only rule-triggered rows carry due_since; dates must not all match price_as_of."""
    dated_rows = [r for r in built_buy_list["rows"] if r.get("due_since")]
    assert len(dated_rows) == 1
    assert dated_rows[0]["instrument_id"] == "COPX"
    assert dated_rows[0]["due_since"] != built_buy_list["price_as_of"]


def test_non_ready_rows_have_no_due_since(built_buy_list):
    for r in built_buy_list["rows"]:
        if r["status_key"] in ("waiting", "approaching", "done"):
            assert r.get("due_since") in (None, ""), (r["instrument_id"], r["status_key"])


def test_ready_gaps_listed_in_ledger_gaps(built_buy_list):
    gaps = {(g["instrument_id"], g["tranche"]) for g in built_buy_list["ledger_gaps"]}
    for r in built_buy_list["rows"]:
        if r["status_key"] == "ready":
            assert (r["instrument_id"], r["tranche"]) in gaps