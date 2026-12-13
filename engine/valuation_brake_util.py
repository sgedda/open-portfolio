"""Rule 4b valuation brake — forward from 2026-12-13 only."""
from __future__ import annotations

VALUATION_BRAKE_EFFECTIVE_DATE = "2026-12-13"


def valuation_brake_active(as_of: str, invested_pct: float, dial_target_pct: float, cfg: dict) -> bool:
    """True when drop tranches should execute at half nominal size."""
    if not as_of or as_of < VALUATION_BRAKE_EFFECTIVE_DATE:
        return False
    vb = cfg.get("valuation_brake") or {}
    if not vb.get("enabled"):
        return False
    return invested_pct > dial_target_pct + 0.05