#!/usr/bin/env python3
"""Refresh indicator_episode_history.json from committed Shiller + site sparklines (no network)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from config import load_portfolio


def spark_full(site: str, group: str, ind_id: str) -> list[dict]:
    path = os.path.join(site, "indicators", "sparklines", f"{group}.json")
    if not os.path.isfile(path):
        return []
    data = json.load(open(path))
    series = (data.get(ind_id) or {}).get("full") or []
    return [{"date": p["date"], "value": float(p["value"])} for p in series]


def main():
    cfg = load_portfolio("open-portfolio")
    site = os.path.join(ROOT, "site", "public", "data")
    out = {
        "us-buffett": spark_full(site, "valuation", "buffett_indicator"),
        "buffett_indicator": spark_full(site, "valuation", "buffett_indicator"),
        "copper-gold": spark_full(site, "commodities_fx", "copper_gold_ratio"),
        "copper_gold_ratio": spark_full(site, "commodities_fx", "copper_gold_ratio"),
        "gold-nominal": spark_full(site, "commodities_fx", "gold"),
        "gold": spark_full(site, "commodities_fx", "gold"),
        "brent-oil": spark_full(site, "commodities_fx", "brent_oil"),
        "brent_oil": spark_full(site, "commodities_fx", "brent_oil"),
        "wti-oil": spark_full(site, "commodities_fx", "wti_oil"),
        "wti_oil": spark_full(site, "commodities_fx", "wti_oil"),
    }
    path = os.path.join(cfg["_dir"], "data", "indicator_episode_history.json")
    json.dump(out, open(path, "w"), indent=2)
    print("wrote", path)


if __name__ == "__main__":
    main()