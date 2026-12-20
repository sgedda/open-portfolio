"""Cheap vs history build artefacts and value-context citations."""
import json
import os
import re
import subprocess

import yaml

ROOT = os.path.join(os.path.dirname(__file__), "..")
DATA = os.path.join(ROOT, "site", "public", "data", "cheap_vs_history.json")
CTX = os.path.join(ROOT, "portfolios", "open-portfolio", "data", "value_context.yaml")


def test_cheap_vs_history_json_present():
    assert os.path.isfile(DATA)
    d = json.load(open(DATA))
    assert d.get("items")
    assert d.get("disclaimer")
    assert d.get("section_explainer")
    for it in d["items"]:
        assert "source_url" in it and it["source_url"].startswith("http")
        if it.get("percentile") is not None:
            assert 0 <= it["percentile"] <= 100


def test_percentile_sort_matches_cheap_first():
    d = json.load(open(DATA))
    pcts = [it["percentile"] for it in d["items"] if it.get("percentile") is not None]
    assert pcts == sorted(pcts)


def test_value_context_bullets_have_citations():
    ctx = yaml.safe_load(open(CTX))
    url_re = re.compile(r"^https?://")
    for iid, block in (ctx.get("items") or {}).items():
        for key in ("structural_bullets", "not_a_trap_signals"):
            for bullet in block.get(key) or []:
                assert bullet.get("text"), f"{iid} missing text"
                sources = bullet.get("sources") or []
                assert sources, f"{iid} bullet lacks sources: {bullet['text'][:40]}"
                for s in sources:
                    assert url_re.match(s.get("url", "")), f"{iid} bad url"


GENERIC_URL_PATTERNS = [
    re.compile(r"shillerdata\.com/ie_data\.htm$"),
    re.compile(r"bis\.org/statistics/totaltopic\.htm$"),
    re.compile(r"gold\.org/goldhub/data/gold-demand-trends$"),
    re.compile(r"stats\.gov\.cn/english/?$"),
    re.compile(r"msci\.com/msci-china-index/?$"),
    re.compile(r"mckinsey\.com/mgi/our-research/?$"),
    re.compile(r"oecd\.org/economy/china-economic-snapshot/?$"),
    re.compile(r"lseg\.com/en/data-analytics/financial-data/indices/?$"),
]


def _iter_context_urls(ctx: dict):
    for iid, block in (ctx.get("items") or {}).items():
        for key in ("structural_bullets", "not_a_trap_signals"):
            for bullet in block.get(key) or []:
                for s in bullet.get("sources") or []:
                    url = (s.get("url") or "").strip()
                    if url:
                        yield iid, url


def test_site_data_has_no_dead_shiller_ie_data_htm():
    for rel in ("site/public/data/indicators.json", "site/public/data/cheap_vs_history.json"):
        path = os.path.join(ROOT, rel)
        text = open(path).read()
        assert "ie_data.htm" not in text, rel


def test_value_context_citation_urls_reachable():
    ctx = yaml.safe_load(open(CTX))

    def check_url(iid: str, url: str) -> None:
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
        if not code_s.isdigit():
            raise AssertionError(f"{iid} {url} curl failed: {r.stderr.strip()}")
        code = int(code_s)
        # Some citation hosts return 403 to CI bot User-Agents but are still valid links.
        assert 200 <= code < 400 or code == 403, f"{iid} {url} HTTP {code}"

    for iid, url in _iter_context_urls(ctx):
        check_url(iid, url)


def test_value_context_urls_not_generic_landings():
    ctx = yaml.safe_load(open(CTX))

    def bad(url: str) -> bool:
        return any(p.search(url.rstrip("/")) for p in GENERIC_URL_PATTERNS)

    for iid, block in (ctx.get("items") or {}).items():
        for key in ("structural_bullets", "not_a_trap_signals"):
            for bullet in block.get(key) or []:
                for s in bullet.get("sources") or []:
                    assert not bad(s.get("url", "")), f"{iid} generic url: {s.get('url')}"


def test_no_regional_cape_items_in_payload():
    d = json.load(open(DATA))
    kinds = {it["kind"] for it in d["items"]}
    assert "regional_cape" not in kinds
    assert any("Research Affiliates" in n["reason"] for n in d.get("not_covered") or [])


def test_shiller_cape_full_series_episode_stats():
    import sys

    sys.path.insert(0, os.path.join(ROOT, "engine"))
    from config import load_portfolio
    from cheap_episodes import compute_cheap_episodes
    from cheap_indicator_history import shiller_cape_monthly

    cfg = load_portfolio("open-portfolio")
    ep = compute_cheap_episodes(shiller_cape_monthly(cfg))
    assert ep["episode_count"] == 12
    assert ep["longest_duration_months"] == 170
    assert ep["worst_further_change_pct_across_episodes"] == -65.58


def test_dashboard_aligned_percentiles_match_indicators_json():
    ind_path = os.path.join(ROOT, "site", "public", "data", "indicators.json")
    d = json.load(open(DATA))
    by_id = {b["id"]: b for b in json.load(open(ind_path))["indicators"]}
    for it in d["items"]:
        if it.get("percentile_source") != "indicators_dashboard_full":
            continue
        box = by_id[it["indicator_id"]]
        full = (box.get("windows") or {}).get("full") or {}
        assert full.get("available"), it["id"]
        assert it["percentile"] == full["percentile"], it["id"]


def test_no_yahoo_gold_silver_pin_file():
    assert not os.path.isfile(
        os.path.join(ROOT, "portfolios", "open-portfolio", "data", "gold_silver_ratio_history.json")
    )


def test_fetch_regional_valuation_removed():
    assert not os.path.isfile(os.path.join(ROOT, "engine", "fetch_regional_valuation.py"))


def test_rebuild_matches_committed():
    import sys

    sys.path.insert(0, os.path.join(ROOT, "engine"))
    from config import load_portfolio
    from cheap_vs_history_build import build_cheap_vs_history

    cfg = load_portfolio("open-portfolio")
    site = os.path.join(ROOT, "site", "public", "data")
    fresh = build_cheap_vs_history(site, cfg, fetch_allowed=False)
    pinned = json.load(open(DATA))
    assert len(fresh["items"]) == len(pinned["items"])
    by_id = {x["id"]: x for x in pinned["items"]}
    for it in fresh["items"]:
        p = by_id[it["id"]]
        assert it["percentile"] == p["percentile"]
        assert it["band"] == p["band"]
        if it["id"] == "us-shiller-cape":
            assert it["cheap_episodes"]["episode_count"] == p["cheap_episodes"]["episode_count"]
        if it["id"] == "gold-nominal":
            assert "e+" not in it["value_display"].lower()
        if it["id"] in ("gold-silver", "copper-gold"):
            assert "modified" in (it.get("license_note") or "")

def test_indicator_link_labels_match_dashboard_source_names():
    import sys

    sys.path.insert(0, os.path.join(ROOT, "engine"))
    from cheap_vs_history_build import _dashboard_source_label, _indicator_link_label_world_bank

    ind_path = os.path.join(ROOT, "site", "public", "data", "indicators.json")
    boxes = {b["id"]: b for b in json.load(open(ind_path))["indicators"]}
    slug_to_ind = {
        "gold-nominal": "gold",
        "brent-oil": "brent_oil",
        "wti-oil": "wti_oil",
        "copper-gold": "copper_gold_ratio",
    }
    d = json.load(open(DATA))
    items = {it["id"]: it for it in d["items"]}
    for slug, ind_id in slug_to_ind.items():
        box = boxes[ind_id]
        expected = _indicator_link_label_world_bank(box)
        assert items[slug].get("indicator_link_label") == expected, slug
        assert _dashboard_source_label(box) in (items[slug]["indicator_link_label"] or ""), slug