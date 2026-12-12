"""Parse pinned World Bank Pink Sheet monthly commodity prices (CC BY 4.0)."""
from __future__ import annotations

import json
import os
import re
from typing import Any

# Document URL changes ~yearly; pinned workbook copy in repo for OP_SKIP_FETCH.
PINK_SHEET_DOC = (
    "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/"
    "related/CMO-Historical-Data-Monthly.xlsx"
)
LICENSE = "CC BY 4.0 (World Bank Data Access and Licensing)"

COL = {
    "brent_oil": 2,
    "wti_oil": 4,
    "copper": 64,
    "gold": 69,
    "silver": 71,
}


def pinned_pink_json_path(cfg: dict) -> str:
    return os.path.join(cfg["_dir"], "data", "world_bank_commodity_monthly.json")


def pinned_pink_xlsx_path(cfg: dict) -> str:
    return os.path.join(cfg["_dir"], "data", "world_bank_pink_sheet_monthly.xlsx")


def _ym_from_wb(s: str) -> str | None:
    if not s or not isinstance(s, str):
        return None
    m = re.match(r"^(\d{4})M(\d{1,2})$", s.strip())
    if not m:
        return None
    return f"{int(m.group(1))}-{int(m.group(2)):02d}"


def _num(x) -> float | None:
    if x is None or x in ("…", "..", "..."):
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def parse_pink_xlsx(path: str) -> dict[str, list[dict]]:
    import openpyxl

    ws = openpyxl.load_workbook(path, read_only=True, data_only=True)["Monthly Prices"]
    rows = list(ws.iter_rows(values_only=True))
    series: dict[str, list[dict]] = {k: [] for k in COL}
    for row in rows[6:]:
        ym = _ym_from_wb(row[0])
        if not ym:
            continue
        for key, idx in COL.items():
            v = _num(row[idx]) if idx < len(row) else None
            if v is not None:
                series[key].append({"date": ym, "value": round(v, 6)})
    return series


def _ratio_series(num: list[dict], den: list[dict]) -> list[dict]:
    dm = {p["date"]: p["value"] for p in den}
    out = []
    for p in num:
        d = dm.get(p["date"])
        if d and d != 0:
            out.append({"date": p["date"], "value": round(p["value"] / d, 6)})
    return out


def build_payload_from_xlsx(path: str, *, fetched_at: str) -> dict[str, Any]:
    raw = parse_pink_xlsx(path)
    gold_silver = _ratio_series(raw["gold"], raw["silver"])
    copper_gold = _ratio_series(raw["copper"], raw["gold"])
    return {
        "provenance": {
            "source_name": "World Bank Commodity Price Data (Pink Sheet)",
            "source_url": PINK_SHEET_DOC,
            "license": LICENSE,
            "local_file": os.path.basename(path),
            "fetched_at": fetched_at,
        },
        "series": {
            **raw,
            "gold_silver_ratio": gold_silver,
            "copper_gold_ratio": copper_gold,
        },
    }


def load_pinned_world_bank(cfg: dict) -> dict[str, Any]:
    pin = pinned_pink_json_path(cfg)
    if not os.path.isfile(pin):
        xlsx = pinned_pink_xlsx_path(cfg)
        if os.path.isfile(xlsx):
            import datetime as dt
            from zoneinfo import ZoneInfo

            payload = build_payload_from_xlsx(
                xlsx, fetched_at=dt.datetime.now(ZoneInfo("Europe/Stockholm")).isoformat(timespec="seconds")
            )
            json.dump(payload, open(pin, "w"), indent=2)
            return payload
        return {"series": {}}
    return json.load(open(pin))


def series_as_list(cfg: dict, key: str) -> list[dict]:
    data = load_pinned_world_bank(cfg)
    return list((data.get("series") or {}).get(key) or [])