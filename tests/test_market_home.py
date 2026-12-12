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


def test_fear_greed_gauge_has_no_text_inside_svg():
    path = SITE / "src" / "components" / "FearGreedGauge.astro"
    src = path.read_text(encoding="utf-8")
    svg_blocks = re.findall(r"<svg[\s\S]*?</svg>", src, flags=re.IGNORECASE)
    assert svg_blocks, "expected SVG in FearGreedGauge"
    for block in svg_blocks:
        assert "<text" not in block.lower(), "gauge score/labels must be HTML, not SVG text"


def test_rule_stance_rulebook_links_use_slash_before_hash():
    import json

    data = json.loads((HERE / "site" / "public" / "data" / "rule_stance.json").read_text())
    for d in data.get("drivers") or []:
        href = d.get("rulebook_href") or ""
        if "#" in href:
            assert href.startswith("/rulebook/#"), href