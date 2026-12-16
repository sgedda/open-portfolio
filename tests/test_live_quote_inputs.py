"""live_quote_inputs.json matches engine builder (deterministic)."""
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "engine"))


def test_live_quote_inputs_recompute():
    from config import load_portfolio
    from live_quote_inputs_build import build_live_quote_inputs

    cfg = load_portfolio("open-portfolio")
    snap_path = os.path.join(ROOT, "site", "public", "data", "snapshot.json")
    out_path = os.path.join(ROOT, "site", "public", "data", "live_quote_inputs.json")
    assert os.path.isfile(out_path), "run build_site_data with OP_SKIP_FETCH=1"
    snap = json.load(open(snap_path))
    built = json.load(open(out_path))
    fresh = build_live_quote_inputs(cfg, snap)
    assert fresh == built
    assert fresh["benchmark"]["isin"] == "IE00B6R52259"
    btc = next(p for p in fresh["positions"] if p["instrument_id"] == "BTCW")
    assert btc["venue"] == "xlon"