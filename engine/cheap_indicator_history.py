"""Full-resolution histories for cheap-vs-history (not downsampled sparklines)."""
from __future__ import annotations

import json
import os
from typing import Any

from world_bank_pink_sheet import series_as_list


def pinned_shiller_xls(cfg: dict) -> str:
    pin = os.path.join(cfg["_dir"], "data", "valuation", "shiller_ie_data.xls")
    if os.path.isfile(pin):
        return pin
    return os.path.join(cfg["_data"], "valuation", "shiller_ie_data.xls")


def _shiller_rows(cfg: dict) -> list[dict[str, Any]]:
    path = pinned_shiller_xls(cfg)
    if not os.path.isfile(path) or os.path.getsize(path) < 1000:
        return []
    import xlrd

    s = xlrd.open_workbook(path).sheet_by_name("Data")
    rows = []
    for r in range(8, s.nrows):
        d = s.cell_value(r, 0)
        if not isinstance(d, float):
            continue
        yr = int(d)
        mo = round((d - yr) * 100)
        ym = f"{yr}-{mo:02d}"
        rows.append(
            {
                "month": ym,
                "cape": s.cell_value(r, 12),
                "price": s.cell_value(r, 1),
                "earn": s.cell_value(r, 3),
            }
        )
    return rows


def shiller_cape_monthly(cfg: dict) -> list[dict]:
    out = []
    for row in _shiller_rows(cfg):
        c = row["cape"]
        if isinstance(c, float):
            out.append({"date": row["month"], "value": float(c)})
    return out


def shiller_trailing_pe_monthly(cfg: dict) -> list[dict]:
    out = []
    for row in _shiller_rows(cfg):
        p, e = row["price"], row["earn"]
        if isinstance(p, float) and isinstance(e, float) and e > 0:
            out.append({"date": row["month"], "value": round(float(p) / float(e), 4)})
    return out


def buffett_quarterly(cfg: dict) -> list[dict]:
    path = os.path.join(cfg["_dir"], "data", "buffett_indicator_quarterly.json")
    if not os.path.isfile(path):
        return []
    return json.load(open(path)).get("history") or []


def episode_points_for_indicator(cfg: dict, slug: str, ind_id: str) -> list[dict]:
    if slug == "us-shiller-cape" or ind_id == "cape":
        return shiller_cape_monthly(cfg)
    if slug == "us-trailing-pe" or ind_id == "sp500_trailing_pe":
        return shiller_trailing_pe_monthly(cfg)
    if slug == "us-buffett" or ind_id == "buffett_indicator":
        return buffett_quarterly(cfg)
    wb_map = {
        "copper-gold": "copper_gold_ratio",
        "copper_gold_ratio": "copper_gold_ratio",
        "gold-nominal": "gold",
        "gold": "gold",
        "brent-oil": "brent_oil",
        "brent_oil": "brent_oil",
        "wti-oil": "wti_oil",
        "wti_oil": "wti_oil",
        "gold-silver": "gold_silver_ratio",
    }
    key = wb_map.get(slug) or wb_map.get(ind_id)
    if key:
        return series_as_list(cfg, key)
    return []


def chart_points_from_history(hist: list[dict], max_chart: int = 120) -> list[dict]:
    if len(hist) <= max_chart:
        return hist
    step = max(1, len(hist) // max_chart)
    out = hist[::step]
    if out[-1]["date"] != hist[-1]["date"]:
        out.append(hist[-1])
    return out