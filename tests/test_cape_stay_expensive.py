#!/usr/bin/env python3
"""CAPE 'stay expensive' note: stats from pinned Shiller + citation URLs."""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
ENGINE = os.path.join(ROOT, "engine")
if ENGINE not in sys.path:
    sys.path.insert(0, ENGINE)


def _cfg():
    from config import load_portfolio

    return load_portfolio("open-portfolio")


def test_stay_expensive_stats_match_shiller():
    from cape_stay_expensive import build_stay_expensive_note
    from cheap_indicator_history import shiller_cape_monthly

    cfg = _cfg()
    site = os.path.join(ROOT, "site", "public", "data")
    note = build_stay_expensive_note(cfg, site)
    series = shiller_cape_monthly(cfg)
    vals = [float(p["value"]) for p in series]
    mean = sum(vals) / len(vals)
    since = [float(p["value"]) for p in series if p["date"] >= "1990-01"]
    pct = 100.0 * sum(1 for v in since if v > mean) / len(since)
    stats = note["computed_stats"]
    assert stats["mean_cape_full_history"] == pytest.approx(round(mean, 2))
    assert stats["pct_months_above_mean_since_1990"] == pytest.approx(round(pct, 1))


def test_btc_2022_stat_not_from_sparkline():
    from bitcoin_usd_daily import peak_to_trough_2021_22

    cfg = _cfg()
    stat = peak_to_trough_2021_22(cfg)
    assert stat["peak_to_trough_pct"] < -70


def test_stay_expensive_json_committed_or_buildable():
    path = os.path.join(ROOT, "site", "public", "data", "cape_stay_expensive.json")
    cheap = os.path.join(ROOT, "site", "public", "data", "cheap_vs_history.json")
    if not os.path.isfile(path):
        pytest.skip("run build_site_data to generate cape_stay_expensive.json")
    note = json.load(open(path))
    assert note["title"] == "Why it might stay expensive"
    assert any("AI" in b["text"] or "productivity" in b["text"] for b in note["for_arguments"])
    cape_item = next(
        i for i in json.load(open(cheap))["items"] if i["id"] == "us-shiller-cape"
    )
    assert cape_item.get("stay_expensive_note", {}).get("title") == note["title"]


def _iter_note_urls(note: dict):
    for key in ("for_arguments", "against_arguments"):
        for bullet in note.get(key) or []:
            for s in bullet.get("sources") or []:
                url = (s.get("url") or "").strip()
                if url.startswith("http"):
                    yield url


def test_stay_expensive_external_citations_reachable():
    path = os.path.join(ROOT, "site", "public", "data", "cape_stay_expensive.json")
    if not os.path.isfile(path):
        from cape_stay_expensive import build_stay_expensive_note

        cfg = _cfg()
        site = os.path.join(ROOT, "site", "public", "data")
        note = build_stay_expensive_note(cfg, site)
    else:
        note = json.load(open(path))

    for url in _iter_note_urls(note):
        r = subprocess.run(
            [
                "curl",
                "-sS",
                "-o",
                "/dev/null",
                "-w",
                "%{http_code}",
                "-A",
                "OpenPortfolioCitationCheck/1.0",
                "-m",
                "60",
                "-L",
                url,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        code_s = (r.stdout or "").strip()
        assert code_s.isdigit(), f"{url} curl failed: {r.stderr}"
        code = int(code_s)
        assert 200 <= code < 400, f"{url} HTTP {code}"