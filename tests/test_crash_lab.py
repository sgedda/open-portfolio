import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "engine"))

from config import load_portfolio
from crash_lab import simulate, params_from_config


def test_simulate_runs_on_synthetic_prices():
    px = {}
    p = 100.0
    for i in range(400):
        d = f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}"
        if i > 200:
            p *= 0.998
        elif i > 250:
            p *= 0.99
        else:
            p *= 1.0003
        px[d] = p
    dates = sorted(px)
    vix = {d: 18.0 for d in dates}
    vix_dates = dates
    tbill = {d: 2.0 for d in dates}

    cfg = load_portfolio("open-portfolio")
    params = params_from_config(cfg)
    params["peak_date"] = dates[300]
    params["include_dial_boost"] = False

    out = simulate(px, vix, vix_dates, tbill, dates, dates[:350], cfg, params, nav_start=1_000_000)
    assert out["metrics"]["n_buys"] >= 0
    assert len(out["curve"]) > 100


def test_official_json_exists():
    path = os.path.join(HERE, "site", "public", "data", "crash_lab.json")
    assert os.path.isfile(path), "commit crash_lab.json for OP_SKIP_FETCH builds"
    import json

    data = json.load(open(path))
    assert "crashes" in data and "dotcom" in data["crashes"]