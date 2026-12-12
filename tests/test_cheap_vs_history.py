"""Cheap vs history build artefacts and value-context citations."""
import json
import os
import re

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