#!/usr/bin/env python3
"""Today's trim / profit-taking / rebalance watch list (educational; not advice)."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

from ledger_base_weights import base_weight_pct, base_weights_map, launch_and_tranche_units
from rebalance_calendar import next_quarterly_rebalance_label
from rule_stance_build import _trim_points, rulebook_links, pinned_volatility_path


@dataclass
class _Cand:
    rule_id: str
    rule_label: str
    threshold_pct: float
    current_pct: float
    distance_pp: float
    trim_pp: float
    trim_sek: float
    status_key: str


def _status(distance_pp: float, *, rebalance: bool = False) -> str:
    """§7 rebalance sells only run on monthly/quarterly checks, not daily — never 'trim_now'."""
    if distance_pp <= 0:
        return "close" if rebalance else "trim_now"
    if distance_pp <= 2.0:
        return "close"
    return "far"


STATUS_LABELS = {
    "trim_now": "Trim now",
    "close": "Close",
    "far": "Far",
}


def _satellite_ids(cfg) -> set[str]:
    return {u["id"] for u in cfg["universe"] if u.get("role") == "satellite"}


def _group_members(cfg, spec) -> list[str]:
    if spec == "SATELLITES":
        return [u["id"] for u in cfg["universe"] if u.get("role") == "satellite"]
    if isinstance(spec, list):
        return list(spec)
    return [spec]


def compute_trim_list(
    snapshot: dict,
    cfg: dict,
    rule_stance: dict | None = None,
) -> dict:
    positions = {p["instrument_id"]: p for p in snapshot.get("positions", []) if p.get("instrument_id")}
    total = snapshot.get("total") or {}
    nav = float(total.get("value_base") or 0)
    inv = float(total.get("invested_share_pct") or 0)
    dial_tgt = float(total.get("dial_target_invested_pct") or 60.2)
    rb = rulebook_links(cfg)
    pt = cfg.get("profit_taking") or {}
    trim_hi = float(pt.get("trim_above", 1.5))
    trim_lo = float(pt.get("trim_to", 1.25))
    ai_hi = float(pt.get("ai_trim_above", 1.35))
    ai_lo = float(pt.get("ai_trim_to", 1.15))
    ai_theme = pt.get("ai_theme", "AI")
    rebal = cfg.get("rebalancing") or {}
    cal_band = float(rebal.get("calendar_band", 0.10))
    mon_band = float(rebal.get("monthly_band", 0.30))

    meta = {u["id"]: u for u in cfg["universe"]}
    theme_caps = {k: float(v) * 100 for k, v in (cfg.get("theme_caps") or {}).items()}
    launch_units, _, _ = launch_and_tranche_units(cfg)
    base_w = base_weights_map(cfg, positions)
    tw: dict[str, float] = {}
    tw_target: dict[str, float] = {}
    for pid, pos in positions.items():
        u = meta.get(pid, {})
        th = u.get("theme") or pos.get("theme") or ""
        if th and pid not in ("XEON", "BENCH"):
            tw[th] = tw.get(th, 0.0) + base_w.get(pid, 0.0)
            tw_target[th] = tw_target.get(th, 0.0) + float(pos.get("target_weight_pct") or 0)

    # AI theme aggregate trim (rule §8d)
    ai_ids = [u["id"] for u in cfg["universe"] if u.get("theme") == ai_theme]
    ai_target_pp = sum(float(positions[i].get("target_weight_pct") or 0) for i in ai_ids if i in positions)
    ai_weight_pp = sum(base_w.get(i, 0) for i in ai_ids if i in positions)
    ai_trim_line = ai_hi * ai_target_pp
    ai_trim_to = ai_lo * ai_target_pp
    ai_excess_pp = max(0.0, ai_weight_pp - ai_trim_line)
    ai_theme_active = ai_weight_pp > ai_trim_line + 1e-6

    rows: list[dict] = []

    def best_for(iid: str, cands: list[_Cand]) -> _Cand | None:
        if not cands:
            return None
        cands.sort(key=lambda c: c.distance_pp)
        return cands[0]

    holdings = [
        pid
        for pid, pos in positions.items()
        if pos.get("row_type") not in ("RESERVE", "BENCHMARK", "TOTAL") and pid not in ("XEON", "BENCH")
    ]

    for iid in holdings:
        pos = positions[iid]
        w = base_w.get(iid, base_weight_pct(iid, pos, launch_units))
        tgt = float(pos.get("target_weight_pct") or 0)
        cap = float(pos.get("cap_pct") or 0)
        theme = (meta.get(iid) or {}).get("theme") or pos.get("theme") or ""
        cands: list[_Cand] = []

        if cap > 0 and w > cap + 1e-6:
            excess = w - cap
            cands.append(
                _Cand(
                    "position_cap",
                    "Hard position cap (rulebook §8c)",
                    cap,
                    w,
                    cap - w,
                    excess,
                    nav * excess / 100.0,
                    _status(cap - w, rebalance=False),
                )
            )

        if theme and theme in theme_caps:
            tc = theme_caps[theme]
            if tw.get(theme, 0) > tc + 1e-6:
                share = w / tw[theme] if tw[theme] > 0 else 0
                theme_excess = tw[theme] - tc
                trim_pp = theme_excess * share
                cands.append(
                    _Cand(
                        "theme_cap",
                        f"Theme cap — {theme} (§8c)",
                        tc,
                        tw[theme],
                        tc - tw[theme],
                        trim_pp,
                        nav * trim_pp / 100.0,
                        _status(tc - tw[theme]),
                    )
                )

        for g in cfg.get("group_caps") or []:
            mem = _group_members(cfg, g["members"])
            if iid not in mem:
                continue
            gcap = float(g["cap"]) * 100
            gw = sum(base_w.get(m, 0) for m in mem if m in positions)
            if gw > gcap + 1e-6:
                share = w / gw if gw > 0 else 0
                excess = gw - gcap
                trim_pp = excess * share
                cands.append(
                    _Cand(
                        "group_cap",
                        f"Group cap — {g['members']} (§8c)",
                        gcap,
                        gw,
                        gcap - gw,
                        trim_pp,
                        nav * trim_pp / 100.0,
                        _status(gcap - gw),
                    )
                )

        if tgt > 0 and theme != ai_theme:
            line = trim_hi * tgt
            if w > line + 1e-6:
                trim_to = trim_lo * tgt
                trim_pp = w - trim_to
                cands.append(
                    _Cand(
                        "profit_take",
                        f"Take-profit band — {trim_hi}×→{trim_lo}× target (§8a)",
                        line,
                        w,
                        line - w,
                        trim_pp,
                        nav * trim_pp / 100.0,
                        _status(line - w),
                    )
                )
            else:
                dist = line - w
                cands.append(
                    _Cand(
                        "profit_take",
                        f"Take-profit band — {trim_hi}×→{trim_lo}× target (§8a)",
                        line,
                        w,
                        dist,
                        0.0,
                        0.0,
                        _status(dist),
                    )
                )

        if iid in ai_ids and ai_target_pp > 0:
            if ai_theme_active:
                share = w / ai_weight_pp if ai_weight_pp > 0 else 0
                theme_trim_pp = max(0.0, ai_weight_pp - ai_trim_to) * share
                cands.append(
                    _Cand(
                        "ai_theme_profit",
                        f"AI theme profit-taking — {ai_hi}×→{ai_lo}× dial target (§8d)",
                        ai_trim_line,
                        ai_weight_pp,
                        ai_trim_line - ai_weight_pp,
                        theme_trim_pp,
                        nav * theme_trim_pp / 100.0,
                        _status(ai_trim_line - ai_weight_pp),
                    )
                )
            else:
                dist = ai_trim_line - ai_weight_pp
                cands.append(
                    _Cand(
                        "ai_theme_profit",
                        f"AI theme profit-taking — {ai_hi}×→{ai_lo}× dial target (§8d)",
                        ai_trim_line,
                        ai_weight_pp,
                        dist,
                        0.0,
                        0.0,
                        _status(dist),
                    )
                )

        if rebal.get("members"):
            for basket, lst in rebal["members"].items():
                ids = [x for x in lst if x in positions]
                if iid not in ids:
                    continue
                basket_w = sum(base_w.get(x, 0) for x in ids)
                basket_t = sum(float(positions[x].get("target_weight_pct") or 0) for x in ids)
                if basket_t <= 0:
                    continue
                for band, label in ((cal_band, "10% band vs target"), (mon_band, "30% monthly band")):
                    line = (1 + band) * basket_t
                    if basket_w > line + 1e-6:
                        share = w / basket_w if basket_w > 0 else 0
                        sell_basket = basket_w - basket_t
                        trim_pp = sell_basket * share
                        cands.append(
                            _Cand(
                                "rebalance",
                                f"Rebalancing sell — {basket} basket ({label}, rulebook section 7)",
                                line,
                                basket_w,
                                line - basket_w,
                                trim_pp,
                                nav * trim_pp / 100.0,
                                _status(line - basket_w, rebalance=True),
                            )
                        )
                    else:
                        dist = line - basket_w
                        cands.append(
                            _Cand(
                                "rebalance",
                                f"Rebalancing overweight watch — {basket} ({label}, rulebook section 7)",
                                line,
                                basket_w,
                                dist,
                                0.0,
                                0.0,
                                _status(dist, rebalance=True),
                            )
                        )

        pick = best_for(iid, cands)
        if not pick:
            continue
        rows.append(
            dict(
                instrument_id=iid,
                name=pos.get("name") or (meta.get(iid) or {}).get("name") or iid,
                theme=theme,
                rule_id=pick.rule_id,
                rule_label=pick.rule_label,
                current_pct=round(pick.current_pct, 3),
                threshold_pct=round(pick.threshold_pct, 3),
                distance_pp=round(pick.distance_pp, 3),
                trim_size_pp=round(pick.trim_pp, 3),
                trim_size_sek=round(pick.trim_sek, 0),
                status_key=pick.status_key,
                status_label=STATUS_LABELS[pick.status_key],
                weight_pct=round(w, 3),
                target_weight_pct=round(tgt, 3),
                cap_pct=round(cap, 3) if cap else None,
            )
        )

    rows.sort(key=lambda r: r["distance_pp"])
    trim_now = [r for r in rows if r["status_key"] == "trim_now"]
    watchers = [r for r in rows if r["status_key"] != "trim_now"]
    closest = watchers[:3]

    snap_date = (total.get("snapshot_date") or "")[:10]
    next_rb = next_quarterly_rebalance_label(snap_date) if snap_date else "the next calendar rebalance month"
    return dict(
        title="What the rules would trim today",
        as_of=snap_date,
        nav_sek=round(nav, 2),
        invested_pct=round(inv, 2),
        dial_target_pct=round(dial_tgt, 2),
        valuation_brake_on=bool(rule_stance.get("valuation_brake_on")) if rule_stance else inv > dial_tgt + 0.05,
        weight_basis_note=(
            "Weights here count only the launch (base) sleeve — they **leave out** shares bought via "
            "drop-buy tranches (T1/T2/T3) and fear-buy tranches, matching rulebook sections 7 and 8."
        ),
        next_quarterly_rebalance=next_rb,
        valuation_dial_note=(
            "The invested-share dial and rule 4b valuation brake slow **new buying** when invested share is "
            "above the dial target; they do **not** force sales under the current rulebook. "
            f"Quarterly calendar rebalancing only runs on its set dates — next check: **{next_rb}**."
        ),
        rows=rows,
        trim_now=trim_now,
        empty=len(trim_now) == 0,
        closest_holdings=closest,
        rulebook_hrefs={
            "trim": rb["trim"],
            "rebalance": rb.get("tranche"),  # fallback
        },
    )


def compute_thesis_watch(cfg: dict, snapshot: dict) -> list[dict]:
    """Measurable falsification / watch lines only from pinned data (no invented series)."""
    positions = {p["instrument_id"]: p for p in snapshot.get("positions", []) if p.get("instrument_id")}
    corr_path = os.path.join(cfg["_dir"], "data", "correlation_1y.csv")
    corr: dict[str, float] = {}
    if os.path.isfile(corr_path):
        import csv

        for r in csv.DictReader(open(corr_path)):
            label = (r.get("") or "").strip()
            if label == "BTCW":
                corr["BTCW_BENCH"] = float(r["BENCH"])
            if label == "SGLD":
                corr["SGLD_BENCH"] = float(r["BENCH"])

    tw: dict[str, float] = {}
    tgt: dict[str, float] = {}
    for u in cfg["universe"]:
        th = u.get("theme")
        if not th:
            continue
        p = positions.get(u["id"], {})
        tw[th] = tw.get(th, 0.0) + float(p.get("weight_pct") or 0)
        tgt[th] = tgt.get(th, 0.0) + float(p.get("target_weight_pct") or 0)

    themes = sorted({u.get("theme") for u in cfg["universe"] if u.get("theme")})
    out: list[dict] = []
    for th in themes:
        lines: list[str] = []
        if th == "BTC" and "BTCW_BENCH" in corr:
            c = corr["BTCW_BENCH"]
            lines.append(
                f"Hedge test (thesis): 1-year daily return correlation with MSCI ACWI proxy (BENCH) is {c:.2f}; "
                f"falsification threshold is >0.60 (3-year rolling in thesis — only 1-year pinned here)."
            )
        elif th == "GOLD" and "SGLD_BENCH" in corr:
            c = corr["SGLD_BENCH"]
            lines.append(
                f"Diversifier test (thesis): 1-year correlation with MSCI ACWI proxy (BENCH) is {c:.2f}; "
                f"falsification threshold is >0.50 (3-year rolling in thesis — only 1-year pinned here)."
            )
        elif th == "AI":
            w_ai = tw.get("AI", 0)
            t_ai = tgt.get("AI", 0)
            ratio = w_ai / t_ai if t_ai > 0 else 0
            lines.append(
                f"Pinned: AI theme {w_ai:.2f}% of NAV vs dial-scaled target {t_ai:.2f}% ({ratio:.2f}×). "
                "Hyperscaler capex, IEA electricity demand, and semis forward P/E falsification inputs are "
                "not measurable from pinned data here."
            )
        else:
            lines.append("Thesis falsification checks for this theme are **not measurable from pinned data** (quarterly manual review).")
        out.append(dict(theme=th, summary=" ".join(lines)))
    return out


def build_and_write(cfg, site_out: str, snapshot_path: str, rule_stance_path: str | None = None):
    snapshot = json.load(open(snapshot_path))
    rule_stance = None
    if rule_stance_path and os.path.isfile(rule_stance_path):
        rule_stance = json.load(open(rule_stance_path))
    trim = compute_trim_list(snapshot, cfg, rule_stance)
    trim["thesis_watch"] = compute_thesis_watch(cfg, snapshot)
    out_path = os.path.join(site_out, "trim_list_today.json")
    json.dump(trim, open(out_path, "w"), indent=2)
    return out_path, trim