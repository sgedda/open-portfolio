"""Pinned federal debt ÷ GDP (FRED GFDEGDQ188S) parses and feeds charts."""
from __future__ import annotations

import json
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
ENGINE = os.path.join(ROOT, "engine")
sys.path.insert(0, ENGINE)

PINNED = os.path.join(ROOT, "portfolios", "open-portfolio", "data", "federal_debt_gdp_quarterly.json")
CAPE_NOTE = os.path.join(ROOT, "site", "public", "data", "cape_stay_expensive.json")


def _cfg():
    from config import load_portfolio

    return load_portfolio("open-portfolio")


def test_pinned_federal_debt_gdp_parses():
    assert os.path.isfile(PINNED), "run build_cheap_history_pins or debt fetch once"
    raw = json.load(open(PINNED))
    prov = raw["provenance"]
    assert prov["series_id"] == "GFDEGDQ188S"
    assert prov["source_url"] == "https://fred.stlouisfed.org/series/GFDEGDQ188S"
    assert prov.get("fetched_at")
    hist = raw["history"]
    assert len(hist) >= 200
    for row in hist:
        assert "date" in row and "value" in row
        float(row["value"])


def test_chart_latest_matches_pinned():
    from federal_debt_gdp import build_debt_gdp_chart

    cfg = _cfg()
    chart = build_debt_gdp_chart(cfg)
    pinned_last = json.load(open(PINNED))["history"][-1]
    assert chart["latest"]["date"] == pinned_last["date"]
    assert chart["latest"]["value"] == pytest.approx(float(pinned_last["value"]), rel=0, abs=1e-4)
    assert chart["points"][-1]["value"] == pytest.approx(float(pinned_last["value"]), rel=0, abs=1e-4)


def test_cape_stay_expensive_debt_chart_matches_pinned():
    if not os.path.isfile(CAPE_NOTE):
        pytest.skip("run build_site_data")
    note = json.load(open(CAPE_NOTE))
    chart = note.get("debt_gdp_chart")
    assert chart, "debt_gdp_chart missing from cape_stay_expensive.json"
    pinned_last = json.load(open(PINNED))["history"][-1]
    assert chart["latest"]["date"] == pinned_last["date"]
    assert chart["latest"]["value"] == pytest.approx(float(pinned_last["value"]), rel=0, abs=1e-4)