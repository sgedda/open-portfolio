"""Ledger rule / thesis helpers (no engine data dependencies)."""
THEME_THESIS = {
    "AI": "theses/ai-infrastructure.md",
    "ENERGY": "theses/energy-transition-materials.md",
    "LONGEV": "theses/longevity-healthcare.md",
    "BTC": "theses/bitcoin.md",
    "GOLD": "theses/gold.md",
    "INDIA": "theses/emerging-growth-india.md",
    "OVERFLOW": "theses/value-regions-overflow.md",
}


def _meta(cfg):
    out = {u["id"]: u for u in cfg["universe"]}
    r = cfg["reserve"]
    out[r["id"]] = {**r, "role": "reserve"}
    out["BENCH"] = {**cfg["benchmark"], "role": "benchmark", "id": "BENCH"}
    return out


def thesis_link(cfg, iid):
    if iid == cfg["reserve"]["id"]:
        return "reserve"
    if iid == "BENCH":
        return "benchmark"
    u = _meta(cfg).get(iid, {})
    if u.get("role") == "core":
        return "core"
    return THEME_THESIS.get(u.get("theme"), "core")


def rule_map(engine_rule):
    if engine_rule in ("T1", "T2", "T3"):
        return f"R-DROP-{engine_rule}"
    if engine_rule in ("F1", "F2", "F3"):
        return f"R-FEAR-{engine_rule}"
    if engine_rule == "overflow":
        return "R-OVERFLOW"
    if engine_rule == "dial/contribution":
        return "R-LAUNCH"
    return "R-LAUNCH"