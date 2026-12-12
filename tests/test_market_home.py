import os
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SITE = HERE / "site"
DIST_HOME = SITE / "dist" / "index.html"


def test_home_market_band_directions():
    r = subprocess.run(
        ["npx", "tsx", "scripts/market-band-selftest.ts"],
        cwd=SITE,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr


def test_home_page_has_no_no_chart_placeholder():
    env = {**os.environ, "OP_SKIP_FETCH": "1"}
    r = subprocess.run(
        ["npm", "run", "build"],
        cwd=SITE,
        capture_output=True,
        text=True,
        env=env,
    )
    assert r.returncode == 0, r.stderr[-1500:]
    html = DIST_HOME.read_text(encoding="utf-8")
    assert "No chart" not in html
    assert "What our rules are doing now" in html
    assert "rule stance" in html.lower()