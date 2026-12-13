#!/usr/bin/env python3
"""Base position weights excluding drop-tranche and fear-tranche units (rulebook §7, §8)."""
from __future__ import annotations

import csv
from collections import defaultdict

from config import load_portfolio


def launch_and_tranche_units(cfg) -> tuple[dict[str, float], dict[str, float], dict[str, float]]:
    launch: dict[str, float] = defaultdict(float)
    tranche: dict[str, float] = defaultdict(float)
    fear: dict[str, float] = defaultdict(float)
    path = cfg["_dir"] + "/ledger/trades.csv"
    for r in csv.DictReader(open(path)):
        if r.get("corrects_id"):
            continue
        iid = r["instrument_id"]
        q = float(r["quantity"] or 0) * (1 if r["side"] == "BUY" else -1)
        rule = (r.get("rule_id") or "").strip()
        if rule == "R-LAUNCH":
            launch[iid] += q
        elif rule.startswith("R-DROP-"):
            tranche[iid] += q
        elif rule.startswith("R-FEAR-"):
            fear[iid] += q
    return dict(launch), dict(tranche), dict(fear)


def base_weight_pct(instrument_id: str, position: dict, launch_units: dict[str, float]) -> float:
    """Weight % of NAV for the launch (base) sleeve only, excluding tranche/fear units."""
    total_u = float(position.get("units") or 0)
    if total_u <= 0:
        return float(position.get("weight_pct") or 0)
    base_u = launch_units.get(instrument_id, 0.0)
    if base_u <= 0:
        return 0.0
    return float(position["weight_pct"]) * (base_u / total_u)


def base_weights_map(cfg, positions: dict[str, dict]) -> dict[str, float]:
    launch, _, _ = launch_and_tranche_units(cfg)
    return {iid: base_weight_pct(iid, pos, launch) for iid, pos in positions.items()}