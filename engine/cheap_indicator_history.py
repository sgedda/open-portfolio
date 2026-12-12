"""Full-resolution monthly histories for cheap-vs-history episodes (not downsampled sparklines)."""
from __future__ import annotations

import json
import os
from typing import Any


def pinned_shiller_xls(cfg: dict) -> str:
    pin = os.path.join(cfg["_dir"], "data", "valuation", "shiller_ie_data.xls")
    if os.path.isfile(pin):
        return pin
    return os.path.join(cfg["_data"], "valuation", "shiller_ie_data.xls")


def pinned_gold_silver_path(cfg: dict) -> str:
    pin = os.path.join(cfg["_dir"], "data", "gold_silver_ratio_history.json")
    if os.path.isfile(pin):
        return pin
    return os.path.join(cfg["_data"], "gold_silver_ratio_history.json")


def pinned_episode_histories_path(cfg: dict) -> str:
    return os.path.join(cfg["_dir"], "data", "indicator_episode_history.json")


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
        cape = s.cell_value(r, 12)
        price = s.cell_value(r, 1)
        earn = s.cell_value(r, 3)
        rows.append({"month": ym, "cape": cape, "price": price, "earn": earn})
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


def load_committed_indicator_history(cfg: dict, key: str) -> list[dict]:
    path = pinned_episode_histories_path(cfg)
    if not os.path.isfile(path):
        return []
    data = json.load(open(path))
    return data.get(key) or []


def episode_points_for_indicator(cfg: dict, slug: str, ind_id: str) -> list[dict]:
    if slug == "us-shiller-cape" or ind_id == "cape":
        return shiller_cape_monthly(cfg)
    if slug == "us-trailing-pe" or ind_id == "sp500_trailing_pe":
        return shiller_trailing_pe_monthly(cfg)
    return load_committed_indicator_history(cfg, slug) or load_committed_indicator_history(cfg, ind_id)


def chart_points_from_history(hist: list[dict], max_chart: int = 120) -> list[dict]:
    if len(hist) <= max_chart:
        return hist
    step = max(1, len(hist) // max_chart)
    out = hist[::step]
    if out[-1]["date"] != hist[-1]["date"]:
        out.append(hist[-1])
    return out