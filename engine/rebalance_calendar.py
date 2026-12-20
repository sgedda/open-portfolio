"""Quarterly rebalance calendar labels (rulebook §7)."""
from __future__ import annotations

import datetime as dt

_REBALANCE_MONTHS = (1, 4, 7, 10)


def next_quarterly_rebalance_label(from_date: str) -> str:
    """Plain label for the next Jan/Apr/Jul/Oct rebalance check after ``from_date``."""
    d = dt.date.fromisoformat(from_date[:10])
    for year in (d.year, d.year + 1):
        for month in _REBALANCE_MONTHS:
            cand = dt.date(year, month, 1)
            if cand > d:
                name = cand.strftime("%B %Y")
                return f"first trading day of {name} (calendar rebalance, rulebook §7)"
    return "first trading day of January (calendar rebalance, rulebook §7)"