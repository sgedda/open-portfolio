"""Rule 4b valuation brake — forward from 2026-12-13 only."""
from __future__ import annotations

VALUATION_BRAKE_EFFECTIVE_DATE = "2026-12-13"
PORTFOLIO_LAUNCH_DATE = "2026-12-09"


def portfolio_launch_date(cfg: dict) -> str:
    return ((cfg.get("portfolio") or {}).get("inception_date") or PORTFOLIO_LAUNCH_DATE)[:10]


def rules_evaluation_as_of(snapshot: dict, volatility: dict) -> str:
    """Same as-of date for stance dial and buy list (snapshot weights vs latest vol closes)."""
    snapshot_date = ((snapshot.get("total") or {}).get("snapshot_date") or "")[:10]
    price_as_of = ""
    for row in (volatility.get("instruments") or {}).values():
        if row.get("last_date"):
            price_as_of = max(price_as_of, row["last_date"])
    if snapshot_date and price_as_of:
        return max(snapshot_date, price_as_of)
    return price_as_of or snapshot_date


def valuation_brake_active(as_of: str, invested_pct: float, dial_target_pct: float, cfg: dict) -> bool:
    """True when drop tranches should execute at half nominal size."""
    if not as_of or as_of < VALUATION_BRAKE_EFFECTIVE_DATE:
        return False
    vb = cfg.get("valuation_brake") or {}
    if not vb.get("enabled"):
        return False
    return invested_pct > dial_target_pct + 0.05