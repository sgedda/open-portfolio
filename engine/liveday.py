"""Day-one allocation, snapshots and returns computed from the ledger (rulebook §1, §11).

Ledger files (append-only) live in portfolios/<name>/ledger/:
  trades.csv      one row per paper trade; positions are rebuilt from it (units, signed by side)
  cash_flows.csv  launch capital and monthly contributions, one row per portfolio/benchmark
  snapshots.csv   one row per instrument per snapshot date (written by `cli.py snapshot`)
Only traded prices are stored in the ledger (with source and fetch time); raw third-party price histories stay in the data cache."""
import csv, json, os, datetime as dt
from zoneinfo import ZoneInfo
import engine as E

def _rows(path):
    if not os.path.exists(path): return []
    return list(csv.DictReader(open(path)))

def positions(cfg):
    units = {}
    for r in _rows(os.path.join(cfg["_dir"], "ledger", "trades.csv")):
        if r.get("corrects_id"): continue
        q = float(r["quantity"] or 0) * (1 if r["side"] == "BUY" else -1)
        units[r["instrument_id"]] = units.get(r["instrument_id"], 0.0) + q
    return units

def flows(cfg, who):
    out = []
    for r in _rows(os.path.join(cfg["_dir"], "ledger", "cash_flows.csv")):
        if r.get("applies_to", "").upper() == who and not r.get("corrects_id"):
            out.append((dt.date.fromisoformat(r["date"]), float(r["amount_base"] or r["amount"])))
    return sorted(out)

def dayone(cfg):
    ids = [u["id"] for u in cfg["universe"]] + ["BENCH", "XEON"]
    env = E.Env(ids); last = max(env.P["BENCH"])
    r, tr, _ = E.run(E.V3, env, last, last, launch=float(cfg["portfolio"]["launch_capital"]))
    fw = r["final_weights"]; tot = sum(v["sek"] for v in fw.values())
    print(f"Launch-day allocation, prices of {last} (recompute on the actual launch day). NAV after costs {tot:,.0f} {cfg['portfolio']['base_currency']}")
    print(f"{'id':6}{'target %NAV':>12}{'SEK':>12}{'%NAV':>8}")
    for i, v in fw.items():
        t = r["targets_last"].get(i); print(f"{i:6}{('%.2f' % (100*t)) if t is not None else '-':>12}{v['sek']:>12,}{v['pct']:>8}")
    print("tranches bought on launch day:", [(t[2], t[4]) for t in tr if t[4][:1] in "TF"])
    if r.get("pending_trend_tranches") or r.get("pending_trend_fear"):
        print("waiting for price > %d-day average (trend filter %s, rulebook v2.2):" % (E.MA_DAYS, r.get("trend_variant")), r.get("pending_trend_tranches"), r.get("pending_trend_fear") or "")
    json.dump(dict(result=r, trades=tr), open(os.path.join(cfg["_data"], "dayone_live.json"), "w"), indent=1, default=str)

def returns(cfg):
    snaps = _rows(os.path.join(cfg["_dir"], "ledger", "snapshots.csv"))
    if not snaps:
        print("ledger/snapshots.csv has no rows yet (portfolio not launched) - nothing to compute."); return
    # totals per snapshot date
    by = {}
    for s in snaps:
        by.setdefault(s["snapshot_date"], []).append(s)
    dates = sorted(by)
    def total(d, key):
        return sum(float(x[key] or 0) for x in by[d] if x.get(key) not in (None, ""))
    cfs = flows(cfg, "PORTFOLIO"); bcfs = flows(cfg, "BENCHMARK")
    twr = 1.0; prev = None; out = []
    for i, d in enumerate(dates):
        v = total(d, "value_base"); cf = sum(a for dd, a in cfs if (i > 0 and dates[i-1] < dd.isoformat() <= d) or (i == 0 and dd.isoformat() == d))
        if i == 0: twr = v / cf if cf else 1.0
        else: twr *= (v - cf) / prev
        prev = v; out.append((d, v, twr - 1))
    lastd = dt.date.fromisoformat(dates[-1])
    x = E.xirr([(d, -a) for d, a in cfs] + [(lastd, prev)]) if cfs else None
    print(f"as of {dates[-1]}: value {prev:,.0f}  TWR {100*(twr-1):.2f}%  XIRR {100*x:.2f}%" if x is not None else "")

def snapshot(cfg):
    """Write today's snapshot rows (one per instrument) from the ledger positions and the cached closes."""
    units = positions(cfg)
    ids = [u["id"] for u in cfg["universe"]] + ["BENCH", "XEON"]
    env = E.Env(ids); last = max(env.P["BENCH"])
    if not units:
        print("ledger/trades.csv has no trades yet (portfolio not launched): no snapshot written."); return
    vals = {i: q * env.sek(i, last) for i, q in units.items()}
    nav = sum(vals.values()); now = dt.datetime.now(ZoneInfo(cfg["portfolio"]["timezone"])).isoformat(timespec="seconds")
    path = os.path.join(cfg["_dir"], "ledger", "snapshots.csv")
    hdr = next(csv.reader(open(path)))
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=hdr)
        for i, q in units.items():
            row = {h: "" for h in hdr}
            row.update(snapshot_id=f"S-{last.replace('-', '')}", snapshot_date=last, generated_at=now, row_type="POSITION", instrument_id=i, units=round(q, 6),
                       price=env.P[i][last], currency=env.ccy[i], value_base=round(vals[i], 2), weight_pct=round(100 * vals[i] / nav, 2), price_source="Yahoo Finance chart API")
            w.writerow(row)
    print(f"snapshot {last}: NAV {nav:,.0f}")
