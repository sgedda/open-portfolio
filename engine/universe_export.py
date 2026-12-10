"""Export site-friendly instrument metadata from universe.csv (single source of truth)."""
import csv
import os


def load_universe_csv(path):
    rows = list(csv.DictReader(open(path)))
    by_id = {}
    for r in rows:
        iid = r["id"]
        role = r["role"]
        by_id[iid] = {
            "id": iid,
            "role": role,
            "role_label": {
                "core": "Core holding",
                "satellite": "Theme / satellite",
                "overflow": "Overflow (cheap regions)",
                "reserve": "Reserve (cash-like)",
                "benchmark": "Benchmark (comparison only)",
            }.get(role, role),
            "theme": r.get("theme", ""),
            "name": r.get("name", ""),
            "isin": r.get("isin", ""),
            "ticker": r.get("ticker", ""),
            "exchange": r.get("exchange", ""),
            "currency": r.get("currency", ""),
            "issuer": r.get("issuer", ""),
            "holds_plain_en": r.get("holds_plain_en", ""),
            "yahoo_symbol": r.get("yahoo_symbol", ""),
            "cap_pct": r.get("cap_pct", ""),
            "target_weight_pct": r.get("target_weight_pct", ""),
        }
    return by_id