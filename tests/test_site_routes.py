import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SITE = HERE / "site"
PAGES = SITE / "src" / "pages"

LEGACY_ROUTES = [
    "/",
    "/holdings/",
    "/trades/",
    "/how-it-works/",
    "/adjust/",
    "/theses/",
    "/crash-lab/",
    "/rulebook/",
    "/glossary/",
    "/changelog/",
    "/disclaimer/",
    "/indicators/",
    "/indicators/outlook/",
    "/indicators/fear-greed/",
    "/crash-playbook/",
]


def test_legacy_routes_have_astro_pages():
    known = {
        "/": PAGES / "index.astro",
        "/holdings/": PAGES / "holdings.astro",
        "/trades/": PAGES / "trades.astro",
        "/how-it-works/": PAGES / "how-it-works.astro",
        "/adjust/": PAGES / "adjust.astro",
        "/theses/": PAGES / "theses" / "index.astro",
        "/crash-lab/": PAGES / "crash-lab.astro",
        "/rulebook/": PAGES / "rulebook.astro",
        "/glossary/": PAGES / "glossary.astro",
        "/changelog/": PAGES / "changelog.astro",
        "/disclaimer/": PAGES / "disclaimer.astro",
        "/indicators/": PAGES / "indicators.astro",
        "/indicators/outlook/": PAGES / "indicators" / "outlook.astro",
        "/indicators/fear-greed/": PAGES / "indicators" / "fear-greed.astro",
        "/crash-playbook/": PAGES / "crash-playbook.astro",
    }
    missing = [r for r, p in known.items() if not p.is_file()]
    assert not missing, missing
    assert (PAGES / "indicators" / "[id].astro").is_file()


def test_legacy_routes_build_to_html():
    env = {**os.environ, "OP_SKIP_FETCH": "1"}
    r = subprocess.run(
        ["npm", "run", "build"],
        cwd=SITE,
        capture_output=True,
        text=True,
        env=env,
    )
    assert r.returncode == 0, r.stderr[-2000:] + r.stdout[-2000:]
    dist = SITE / "dist"
    for route in LEGACY_ROUTES:
        rel = route.strip("/")
        html = dist / "index.html" if not rel else dist / rel / "index.html"
        assert html.is_file(), f"missing build output for {route} ({html})"
    assert (dist / "portfolio" / "index.html").is_file()