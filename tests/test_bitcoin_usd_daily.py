"""Bitcoin USD drawdown uses pinned FRED CBBTCUSD daily — not sparklines."""
from __future__ import annotations

import json
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
ENGINE = os.path.join(ROOT, "engine")
sys.path.insert(0, ENGINE)

PINNED = os.path.join(ROOT, "portfolios", "open-portfolio", "data", "bitcoin_cbbtcusd_daily.json")


def _cfg():
    from config import load_portfolio

    return load_portfolio("open-portfolio")


def test_pinned_cbbtcusd_daily_parses():
    assert os.path.isfile(PINNED)
    raw = json.load(open(PINNED))
    assert raw["provenance"]["series_id"] == "CBBTCUSD"
    assert len(raw["history"]) > 1000
    last = raw["history"][-1]
    assert "date" in last and "value" in last


def test_peak_trough_2021_22_from_daily_not_sparkline():
    from bitcoin_usd_daily import peak_to_trough_2021_22

    cfg = _cfg()
    stat = peak_to_trough_2021_22(cfg)
    assert stat["peak_date"] == "2021-11-08"
    assert stat["trough_date"] == "2022-11-21"
    assert stat["peak_to_trough_pct"] == pytest.approx(-76.7, abs=0.1)
    assert "sparklines" not in json.dumps(stat)


def test_cape_note_btc_matches_daily_pin():
    path = os.path.join(ROOT, "site", "public", "data", "cape_stay_expensive.json")
    if not os.path.isfile(path):
        pytest.skip("run build_site_data")
    from bitcoin_usd_daily import peak_to_trough_2021_22

    cfg = _cfg()
    daily = peak_to_trough_2021_22(cfg)
    note = json.load(open(path))
    btc = note["computed_stats"]["bitcoin_usd_2022"]
    assert btc["peak_to_trough_pct"] == daily["peak_to_trough_pct"]
    assert btc["series_id"] == "CBBTCUSD"
    assert "sparkline" not in str(btc.get("source", "")).lower()