import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "engine"))

from config import load_portfolio
from crash_lab import MARKER_KINDS_CHART, attach_plot_indices, downsample_curve, episode_window, run_crash, simulate, params_from_config
from crash_lab_data import cache_dir


def test_plot_markers_match_chart_events():
    path = os.path.join(HERE, "site", "public", "data", "crash_lab.json")
    data = json.load(open(path))
    for cid, ep in data["crashes"].items():
        events = [m for m in ep["markers"] if m.get("kind") in MARKER_KINDS_CHART]
        assert len(ep["plot_markers"]) == len(events), cid
        for pm in ep["plot_markers"]:
            assert "plot_index" in pm
            assert 0 <= pm["plot_index"] < len(ep["curve"])


def test_downsample_keeps_marker_indices():
    curve = [{"date": f"2020-01-{i+1:02d}", "nav": 100 - i} for i in range(30)]
    markers = [{"date": "2020-01-15", "kind": "tranche"}, {"date": "2020-01-28", "kind": "sell"}]
    ds = downsample_curve(curve, markers, max_points=8)
    pm = attach_plot_indices(ds, markers)
    assert len(pm) == 2


def test_recovery_not_zero_on_peak_day():
    cfg = load_portfolio("open-portfolio")
    cdir = cache_dir(cfg)
    if not os.path.exists(os.path.join(cdir, "yahoo_SPY.csv")):
        return
    r = run_crash(cfg, "covid", cdir)
    rec = r["metrics"]["recovery_days_calendar_rules"]
    assert rec != 0
    assert rec != "not recovered by window end" or r["window"]["end"] < "2021-01-01"


def test_covid_starts_at_peak_not_prior_drawdown():
    cfg = load_portfolio("open-portfolio")
    cdir = cache_dir(cfg)
    if not os.path.exists(os.path.join(cdir, "yahoo_ACWI.csv")):
        return
    r = run_crash(cfg, "covid", cdir)
    assert r["window"]["trade_start"] == "2020-02-19"
    first_day_trades = [t for t in r["trades"] if t["date"] == r["window"]["trade_start"]]
    assert len(first_day_trades) == 0


def test_gross_buys_explainable_with_sells():
    path = os.path.join(HERE, "site", "public", "data", "crash_lab.json")
    data = json.load(open(path))
    for ep in data["crashes"].values():
        m = ep["metrics"]
        assert m["gross_buys_sek"] >= m["net_cash_into_equity_sek"]
        if m["n_sells"]:
            assert m["gross_sells_sek"] > 0


def test_fear_tranche_waits_below_ma_covid_episode():
    """Variant B: fear signals during COVID must still execute after price > 200-day MA (not dropped)."""
    cfg = load_portfolio("open-portfolio")
    cdir = cache_dir(cfg)
    if not os.path.exists(os.path.join(cdir, "yahoo_ACWI.csv")):
        return
    r = run_crash(cfg, "covid", cdir)
    fear_signals = [m for m in r["markers"] if m.get("kind") == "fear_signal"]
    fear_buys = [t for t in r["trades"] if t["rule"].startswith("F")]
    assert fear_signals, "expected VIX fear signals in COVID window"
    assert fear_buys, "blocked fear tranches must wait and buy when trend allows (rulebook §4)"
    assert min(t["date"] for t in fear_buys) > min(m["date"] for m in fear_signals)


def test_crash_lab_includes_v22_and_v23_metrics():
    path = os.path.join(HERE, "site", "public", "data", "crash_lab.json")
    data = json.load(open(path))
    assert data.get("rules_versions_compared") == ["2.2", "2.3"]
    for cid, ep in data["crashes"].items():
        assert "metrics_v22" in ep and "metrics_v23" in ep, cid
        assert ep["metrics"] == ep["metrics_v23"]


def test_pinned_crash_lab_metrics_after_fear_wait_fix():
    path = os.path.join(HERE, "site", "public", "data", "crash_lab.json")
    data = json.load(open(path))
    m = data["crashes"]
    assert abs(m["covid"]["metrics_v23"]["total_return"] - 0.0171) < 1e-4
    assert abs(m["covid"]["metrics_v23"]["max_drawdown"] + 0.3208) < 1e-4
    assert abs(m["covid"]["metrics_v22"]["total_return"] - 0.0171) < 1e-4
    assert abs(m["gfc"]["metrics_v22"]["total_return"] - 0.0193) < 1e-4
    assert abs(m["dotcom"]["metrics_v22"]["total_return"] - 0.0178) < 1e-4
    assert abs(m["dotcom"]["metrics_v23"]["total_return"] - 0.0129) < 1e-4


def test_simulate_runs_on_synthetic_prices():
    px = {}
    p = 100.0
    for i in range(400):
        d = f"2020-{1 + (i // 28):02d}-{1 + (i % 28):02d}"
        p *= 0.9985 if i > 250 else 1.0002
        px[d] = p
    dates = sorted(px)
    vix = {d: 18.0 for d in dates}
    tbill = {d: 2.0 for d in dates}
    cfg = load_portfolio("open-portfolio")
    params = params_from_config(cfg)
    peak = dates[200]
    params["peak_date"] = peak
    trade = [d for d in dates if d >= peak]
    out = simulate(px, vix, dates, tbill, dates, trade, cfg, params, nav_start=1_000_000)
    assert "static_8020_total_return" in out["metrics"]


def test_crash_takeaway_drawdown_wording():
    import subprocess

    site = os.path.join(HERE, "site")
    r = subprocess.run(
        ["npx", "tsx", "scripts/crash-takeaway-selftest.ts"],
        cwd=site,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr