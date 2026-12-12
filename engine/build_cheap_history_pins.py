#!/usr/bin/env python3
"""Refresh pinned cheap-vs-history inputs (World Bank xlsx, FRED Buffett quarterly, Shiller)."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from config import load_portfolio
from indicator_builders_extra import align_quarterly_ratio
from indicators import fetch_fred, sorted_series
from world_bank_pink_sheet import build_payload_from_xlsx, pinned_pink_json_path, pinned_pink_xlsx_path

PINK_URL = (
    "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/"
    "related/CMO-Historical-Data-Monthly.xlsx"
)


def main():
    cfg = load_portfolio("open-portfolio")
    xlsx = pinned_pink_xlsx_path(cfg)
    os.makedirs(os.path.dirname(xlsx), exist_ok=True)
    subprocess.run(
        ["curl", "-sL", "-m", "180", "-A", "Mozilla/5.0", PINK_URL, "-o", xlsx],
        check=True,
    )
    tz = dt.timezone(dt.timedelta(hours=1))
    fetched = dt.datetime.now(tz).isoformat(timespec="seconds")
    payload = build_payload_from_xlsx(xlsx, fetched_at=fetched)
    json.dump(payload, open(pinned_pink_json_path(cfg), "w"), indent=2)

    eq, _, _ = fetch_fred("NCBEILQ027S")
    gdp, _, _ = fetch_fred("GDP")
    hist = align_quarterly_ratio(sorted_series(eq), sorted_series(gdp), num_scale=1 / 1000.0, den_scale=1.0)
    buff = [{"date": d, "value": round(v, 4)} for d, v in hist]
    buff_path = os.path.join(cfg["_dir"], "data", "buffett_indicator_quarterly.json")
    json.dump(
        {
            "provenance": {"source": "FRED NCBEILQ027S ÷ GDP", "fetched_at": fetched},
            "history": buff,
        },
        open(buff_path, "w"),
        indent=2,
    )
    print("wrote", pinned_pink_json_path(cfg), "and", buff_path, "buffett pts", len(buff))


if __name__ == "__main__":
    main()