#!/usr/bin/env python3
"""Deterministic 'rule stance' score for the Markets home page (educational, not advice).

Reads pinned volatility.json, ledger snapshot export, and indicators.json summary.
See METHOD_DOC in output JSON and tests/test_rule_stance.py.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

METHOD_DOC = """
Score range −100 (trimming / profit-taking bias) to +100 (drop-buying and fear-buy pressure). Each block is capped; total is clamped.

1. **VIX fear tranche (rulebook §4a)** — uses pinned VIX close only:
   • VIX ≥ 45 → +35; ≥ 35 → +24; ≥ 28 → +12 (highest tier only, not stacked).
   • VIX < 20 → −8 (fear-unwind threshold; no new fear buys while low).

2. **Drop tranches (§4)** — per instrument with a vol-scaled trigger (from volatility.json):
   For drawdown d = max(0, −drawdown_from_52w_high) and trigger t:
   • Each of T1/T2/T3 at 1.0×, 1.5×, 2.0× t: if d ≥ level, add +10/+7/+5 (halved when rule 4b valuation brake is on: invested share > dial target).
   • If T2 or T3 would fire but last close < 200-day average (variant B), add +70% of those points and mark waiting (not executed yet).
   • If d < t but within 3 pp of T1 → +2 approaching.
   Sum capped at +45.

3. **Trims & caps (§8 / profit-taking)** — from snapshot weights vs cap_pct:
   • weight > 1.5× cap → −14 trim due; > 1.25× cap → −7 elevated; > cap → −3 above cap.
   Sum capped at −45.

4. **Invested-share dial (§5)** — from snapshot invested_share_pct vs dial_target_invested_pct:
   • dial target ≤ 55% → −10 (defensive dial).
   • invested − dial target > 15 pp → −6 (already above dial allocation from launch/tranches).
   • Benchmark drawdown ≥ 10% from 52w high → +8 dial boost deploy context.

5. **Dry powder** — XEON reserve weight as % NAV (information bar only; does not change score).

**Labels** (text always shown): score ≤ −55 Taking profit; ≤ −20 Trimming; ≤ +18 Holding; ≤ +48 Buying; else Buying hard.

**Tie-break:** equal driver magnitude → fear, then largest single-instrument tranche, then dial, then trim.

No holdings are traded on this page; the dial describes rule pressure, not a recommendation.
""".strip()

LABELS = [
    (-100, -55, "Taking profit"),
    (-54, -20, "Trimming"),
    (-19, 18, "Holding"),
    (19, 48, "Buying"),
    (49, 100, "Buying hard"),
]

TRANCHE_MULTS = (("T1", 1.0, 10), ("T2", 1.5, 7), ("T3", 2.0, 5))
FEAR_TIERS = ((45, 35), (35, 24), (28, 12))


def rulebook_links(cfg: dict) -> dict[str, str]:
    from rulebook_anchors import href_for_subsection

    rb = os.path.join(cfg["_dir"], "rulebook.md")
    return {
        "fear": href_for_subsection(rb, "fear tranche"),
        "tranche": href_for_subsection(rb, "drop-buying"),
        "dial": href_for_subsection(rb, "invested-share dial"),
        "trim": href_for_subsection(rb, "Taking profits"),
        "trend": href_for_subsection(rb, "drop-buying"),
    }


@dataclass
class Driver:
    text: str
    contribution: float
    rulebook_href: str

    def as_dict(self):
        c = self.contribution
        disp = int(c) if c == int(c) else round(c, 2)
        return dict(text=self.text, contribution=disp, rulebook_href=self.rulebook_href)


def _label(score: int) -> str:
    for lo, hi, name in LABELS:
        if lo <= score <= hi:
            return name
    return "Holding"


def _fear_points(vix: float, unwind: float, rb: dict[str, str]) -> tuple[float, Driver]:
    if vix < unwind:
        return -8.0, Driver(
            f"VIX {vix:.2f}: below {unwind:.0f} fear-unwind — fear tranche exit rule applies",
            -8.0,
            rb["fear"],
        )
    if vix >= 45:
        return 35.0, Driver(f"VIX {vix:.2f}: F3 tier active (≥45)", 35.0, rb["fear"])
    if vix >= 35:
        return 24.0, Driver(f"VIX {vix:.2f}: F2 tier active (F3 at 45)", 24.0, rb["fear"])
    if vix >= 28:
        return 12.0, Driver(f"VIX {vix:.2f}: F1 tier active (F2 at 35)", 12.0, rb["fear"])
    return 0.0, Driver(f"VIX {vix:.2f}: no fear tranche yet (F1 at 28)", 0.0, rb["fear"])


def _tranche_points(inst_id: str, row: dict, cap_pct: float | None, rb: dict[str, str]) -> tuple[float, list[Driver]]:
    if row.get("error") or "trigger" not in row:
        return 0.0, []
    dd = max(0.0, -float(row["drawdown_from_52w_high"]))
    t = float(row["trigger"])
    above_ma = float(row["last_close"]) > float(row.get("sma200") or 0)
    pts = 0.0
    drivers: list[Driver] = []
    name = row.get("name", inst_id)
    short = inst_id

    for label, mult, weight in TRANCHE_MULTS:
        level = mult * t
        if dd >= level:
            add = float(weight)
            wait = label != "T1" and not above_ma
            if wait:
                add *= 0.7
                drivers.append(
                    Driver(
                        f"{short}: {label} crossed ({dd*100:.1f}% drawdown) — waiting for 200-day average (variant B)",
                        add,
                        rb["trend"],
                    )
                )
            else:
                drivers.append(
                    Driver(
                        f"{short}: {label} crossed ({dd*100:.1f}% vs {level*100:.1f}% trigger) — rule triggered",
                        add,
                        rb["tranche"],
                    )
                )
            pts += add
        elif label == "T1" and dd < t and (t - dd) <= 0.03:
            drivers.append(
                Driver(f"{short}: {((t-dd)*100):.1f} pp from T1 trigger ({t*100:.1f}%)", 2.0, rb["tranche"])
            )
            pts += 2.0
    return pts, drivers


def _trim_points(inst_id: str, weight: float, cap_pct: float, rb: dict[str, str]) -> tuple[float, Driver | None]:
    if cap_pct <= 0:
        return 0.0, None
    ratio = weight / cap_pct
    if ratio > 1.5:
        return -14.0, Driver(f"{inst_id}: {ratio*100:.0f}% of cap — 1.5× trim rule applies", -14.0, rb["trim"])
    if ratio > 1.25:
        return -7.0, Driver(f"{inst_id}: {ratio*100:.0f}% of cap — approaching 1.25× trim band", -7.0, rb["trim"])
    if ratio > 1.0:
        return -3.0, Driver(f"{inst_id}: {((ratio-1)*100):.1f}% above cap — trim not due yet", -3.0, rb["trim"])
    if ratio > 0.97:
        return 0.0, Driver(f"{inst_id}: near cap ({weight:.1f}% vs {cap_pct:.1f}% cap) — trim not due", 0.0, rb["trim"])
    return 0.0, None


def compute_rule_stance(
    volatility: dict,
    snapshot: dict,
    indicators: dict,
    cfg: dict,
) -> dict:
    fz = cfg.get("fear_tranche") or {}
    unwind = float(fz.get("unwind_below", 20))
    vix_box = next((i for i in indicators.get("indicators", []) if i.get("id") == "vix"), None)
    vix = float(vix_box["value"]) if vix_box else None
    if vix is None:
        raise ValueError("indicators.json missing vix value")

    total = snapshot.get("total") or {}
    positions = {p["instrument_id"]: p for p in snapshot.get("positions", []) if p.get("instrument_id")}
    inv = float(total.get("invested_share_pct") or 0)
    dial_tgt = float(total.get("dial_target_invested_pct") or 60.2)

    vol_inst = volatility.get("instruments") or {}
    bench = vol_inst.get("BENCH") or {}
    bench_dd = max(0.0, -float(bench.get("drawdown_from_52w_high", 0)))

    rb = rulebook_links(cfg)
    from rulebook_anchors import href_for_subsection

    brake_href = href_for_subsection(os.path.join(cfg["_dir"], "rulebook.md"), "valuation brake")
    from valuation_brake_util import rules_evaluation_as_of, valuation_brake_active

    rules_as_of = rules_evaluation_as_of(snapshot, volatility)
    valuation_brake_on = valuation_brake_active(rules_as_of, inv, dial_tgt, cfg)
    score = 0.0
    drivers: list[Driver] = []

    fp, fd = _fear_points(vix, unwind, rb)
    score += fp
    if fd:
        drivers.append(fd)

    tranche_raw = 0.0
    tranche_driver_list: list[Driver] = []
    for iid, row in vol_inst.items():
        if iid in ("XEON", "BENCH") or iid not in positions:
            continue
        cap = float(positions[iid].get("cap_pct") or 0)
        tpts, tdrv = _tranche_points(iid, row, cap, rb)
        if valuation_brake_on and tdrv:
            tpts = 0.0
            halved: list[Driver] = []
            brake_tag = " (half size — rule 4b valuation brake)"
            for d in tdrv:
                if d.contribution > 0:
                    c = d.contribution * 0.5
                    txt = d.text if brake_tag.strip(" ()") in d.text else d.text + brake_tag
                    halved.append(Driver(txt, c, d.rulebook_href))
                    tpts += c
                else:
                    halved.append(d)
            tdrv = halved
        tranche_raw += tpts
        tranche_driver_list.extend(tdrv)
    tranche_sum = min(tranche_raw, 45.0)
    score += tranche_sum
    drivers.extend(tranche_driver_list)

    trim_sum = 0.0
    for pid, pos in positions.items():
        if pos.get("row_type") == "RESERVE":
            continue
        w = float(pos.get("weight_pct") or 0)
        cap = float(pos.get("cap_pct") or 0)
        tp, td = _trim_points(pid, w, cap, rb)
        trim_sum += tp
        if td and tp != 0:
            drivers.append(td)
        elif td and tp == 0 and pid in ("SGLD", "BTCW"):
            drivers.append(td)
    trim_sum = max(trim_sum, -45.0)
    score += trim_sum

    dial_pts = 0.0
    if dial_tgt <= 55:
        dial_pts -= 10
        drivers.append(Driver(f"Dial target {dial_tgt:.1f}% invested — defensive CAPE mix (§5)", -10.0, rb["dial"]))
    if inv - dial_tgt > 15:
        dial_pts -= 6
        drivers.append(
            Driver(f"Invested {inv:.1f}% vs dial target {dial_tgt:.1f}% — above dial from launch/tranches", -6.0, rb["dial"])
        )
    if bench_dd >= 0.10:
        dial_pts += 8
        drivers.append(
            Driver(f"Benchmark {bench_dd*100:.1f}% below 52w high — dial drawdown boost zone (§5.2)", 8.0, rb["dial"])
        )
    score += dial_pts

    total_unrounded = fp + tranche_sum + trim_sum + dial_pts
    score_i = int(max(-100, min(100, round(total_unrounded))))
    label = _label(score_i)
    comp_fear = fp
    comp_tranches = tranche_sum
    comp_trims = trim_sum
    comp_dial = dial_pts

    reserve_id = (cfg.get("reserve") or {}).get("id", "XEON")
    xeon = float(positions.get(reserve_id, {}).get("weight_pct") or 0)
    overflow_ids = {"ZPRV", "AVWS", "ZPRX"}
    overflow_w = sum(float(positions.get(o, {}).get("weight_pct") or 0) for o in overflow_ids)
    reserve_pct = round(xeon, 2)
    invested_pct = round(inv, 2)
    deployable_under_rules_pct = round(xeon + overflow_w, 2)
    drop_trigger_holdings: list[str] = []
    for d in tranche_driver_list:
        if d.contribution > 0 and ":" in d.text and "crossed" in d.text:
            iid = d.text.split(":", 1)[0].strip()
            if iid and iid not in drop_trigger_holdings:
                drop_trigger_holdings.append(iid)

    fear_d = next((d for d in drivers if "VIX" in d.text), None)
    dial_drivers = [d for d in drivers if "Dial" in d.text or "Invested" in d.text or "Benchmark" in d.text]
    trim_info = [d for d in drivers if "cap" in d.text.lower() and d.contribution == 0]
    tranche_drivers = [d for d in tranche_driver_list]
    tranche_drivers.sort(key=lambda d: (-abs(d.contribution), d.text))

    top: list[Driver] = []
    if valuation_brake_on:
        top.append(
            Driver(
                f"Valuation brake on (rule 4b) — invested {inv:.1f}% above aim {dial_tgt:.1f}% given valuations; drop tranches at half size",
                0.0,
                brake_href,
            )
        )
    if fear_d:
        top.append(fear_d)
    for d in dial_drivers:
        if d not in top:
            top.append(d)
    if trim_info:
        top.append(trim_info[0])
    for d in tranche_drivers:
        if d not in top:
            top.append(d)
    if tranche_raw > 45:
        top.append(
            Driver(
                f"Tranche contributions sum to +{tranche_raw:.1f} before the +45 cap (−{tranche_raw - 45:.1f} from cap)",
                0.0,
                rb["tranche"],
            )
        )

    inputs_as_of = {
        "snapshot_weights": total.get("snapshot_date") or "",
        "vix_close": vix_box.get("as_of") or "",
        "volatility_triggers": vol_inst.get("CSPX", {}).get("last_date") or "",
    }

    return dict(
        method=METHOD_DOC,
        as_of=inputs_as_of["snapshot_weights"] or inputs_as_of["volatility_triggers"],
        rules_as_of=rules_as_of,
        inputs_as_of=inputs_as_of,
        score=score_i,
        stance_label=label,
        invested_pct=invested_pct,
        reserve_pct=reserve_pct,
        deployable_under_rules_pct=deployable_under_rules_pct,
        deployable_under_rules_note=(
            "Combined weight of the cash reserve fund (XEON) plus overflow small-cap value funds (ZPRV, AVWS, ZPRX) "
            "that the engine may spend first on drop and fear buys (rulebook §6). "
            "Not additive with the invested/reserve bar — overflow sits inside the invested share."
        ),
        valuation_brake_on=valuation_brake_on,
        drop_trigger_holdings=drop_trigger_holdings,
        dial_target_pct=round(dial_tgt, 1),
        vix=round(vix, 2),
        components=dict(
            fear=comp_fear,
            tranches=comp_tranches,
            trims=comp_trims,
            dial=comp_dial,
            total_unrounded=round(total_unrounded, 2),
            tranches_before_cap=round(tranche_raw, 2) if tranche_raw > tranche_sum + 1e-9 else None,
        ),
        drivers=[d.as_dict() for d in top],
        scale_labels=[{"min": lo, "max": hi, "name": name} for lo, hi, name in LABELS],
    )


def pinned_volatility_path(cfg) -> str:
    """Committed inputs for CI / OP_SKIP_FETCH; optional live cache override when present."""
    pinned = os.path.join(cfg["_dir"], "data", "volatility.json")
    if os.path.isfile(pinned):
        return pinned
    return os.path.join(cfg["_data"], "volatility.json")


def build_and_write(cfg, site_out: str, indicators_path: str, snapshot_path: str):
    vol_path = pinned_volatility_path(cfg)
    if not os.path.isfile(vol_path):
        raise FileNotFoundError(f"missing {vol_path} (commit portfolios/.../data/volatility.json or run: python engine/cli.py triggers)")
    volatility = json.load(open(vol_path))
    snapshot = json.load(open(snapshot_path))
    indicators = json.load(open(indicators_path))
    out = compute_rule_stance(volatility, snapshot, indicators, cfg)
    out_path = os.path.join(site_out, "rule_stance.json")
    json.dump(out, open(out_path, "w"), indent=2)
    return out_path, out