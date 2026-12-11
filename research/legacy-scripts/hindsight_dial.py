#!/usr/bin/env python3
"""HINDSIGHT illustration (NOT a track record): trailing 12 months, v1 mix with the invested-share dial and monthly contributions.
Real data: Yahoo Finance daily closes (data/prices_*.csv, Xetra EUR; BTCW London USD) and Shiller monthly CAPE (data/valuation/).
Simplifications: static relative mix of the invested part (target weights / 88%); drop-buying tranches, trend filter, rebalancing trims and trading costs are
NOT simulated; rebalanced to the dial mix at each monthly evaluation; contributions are end-of-day on the first trading day.
All values converted to SEK with same-date Yahoo FX (USDSEK=X, EURSEK=X)."""
import csv, json, os, sys, datetime as dt, statistics
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fetch_cape as fc
D = os.environ.get("OP_DATA_DIR", os.path.expanduser("~/.cache/open-portfolio/open-portfolio"))
MIX = {"IWDA":20,"CNDX":10,"EIMI":8,"VVSM":12,"COPX":5,"REMX":4,"HEAL":7,"BTCW":8,"SGLD":7,"NDIA":7}   # sums to 88
vj = json.load(open(os.path.join(D, "volatility.json")))["instruments"]
def load(sym): return {r[0]:float(r[1]) for r in list(csv.reader(open(os.path.join(D, f"prices_{sym}.csv"))))[1:]}
def yf(sym):
    import subprocess
    j = json.loads(subprocess.run(["curl","-s","-m","40","-A","Mozilla/5.0",f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d"],capture_output=True,text=True).stdout)["chart"]["result"][0]
    from zoneinfo import ZoneInfo
    return {str(dt.datetime.fromtimestamp(t, ZoneInfo("Europe/Stockholm")).date()): c for t, c in zip(j["timestamp"], j["indicators"]["quote"][0]["close"]) if c is not None}
P = {k: load(vj[k]["symbol"]) for k in list(MIX) + ["BENCH", "XEON"]}
fx_eur = yf("EURSEK=X"); fx_usd = yf("USDSEK=X")
def sek(k, d):
    return P[k][d] * (fx_usd[d] if vj[k]["currency"] == "USD" else fx_eur[d])
last = max(P["BENCH"]); start = str(dt.date.fromisoformat(last) - dt.timedelta(days=365))
dates = sorted(d for d in P["BENCH"] if d >= start and all(d in P[k] for k in P) and d in fx_eur and d in fx_usd)
# monthly dial readings from CAPE (lag: value for month M known only from the 1st of month M+2 - conservative)
rows = fc.load(); ps = fc.percentile_series(rows)
cape_by_month = {r["month"]: r["cape"] for r in rows if r["cape"] is not None}
def month_add(m, n):
    y, mo = int(m[:4]), int(m[5:]); t = y * 12 + mo - 1 + n; return f"{t//12}-{t%12+1:02d}"
def dial_for(d):
    m = month_add(d[:7], -2)                       # last completed month known at date d
    while m not in ps: m = month_add(m, -1)
    p = ps[m]
    # benchmark drawdown from its 52-week high (trailing 365 days of closes up to d)
    dd_start = str(dt.date.fromisoformat(d) - dt.timedelta(days=365))
    hi = max(v for k, v in P["BENCH"].items() if dd_start <= k <= d)
    dd = 1 - P["BENCH"][d] / hi
    inv = min(fc.MAX_INV, max(fc.MIN_INV, fc.dial_base(p) + fc.dd_boost(dd)))
    return inv, p, dd, m

# monthly evaluation dates: first trading day of each month (and first date of window)
evals = [dates[0]] + [d for i, d in enumerate(dates) if i > 0 and d[:7] != dates[i-1][:7]]
contribs = set(evals[1:])                        # contributions start with the first monthly date after launch
dial_log = {}
for e in evals:
    dial_log[e] = dial_for(e)

def run(use_dial=True, contrib=True):
    port = bench = 0.0; units = {k: 0.0 for k in list(MIX) + ["XEON"]}; bu = 0.0
    twr_p = twr_b = 1.0; prev_p = prev_b = None; cfs_p = []; cfs_b = []; total_in = 0.0; inv_hist = []
    for i, d in enumerate(dates):
        cf = 0.0
        if i == 0: cf = 1_000_000.0
        elif contrib and d in contribs: cf = 10_000.0
        # value before flow (start of day = previous close)
        if i > 0:
            vp = sum(units[k] * sek(k, d) for k in units); vb = bu * sek("BENCH", d)
            twr_p *= vp / prev_p; twr_b *= vb / prev_b
        else: vp = vb = 0.0
        port = vp + cf; bench = vb + cf; total_in += cf
        if cf: cfs_p.append((d, cf)); cfs_b.append((d, cf))
        if d in evals:
            inv = dial_log[d][0] if use_dial else 0.88
            units = {}
            for k in MIX: units[k] = port * inv * MIX[k] / 88 / sek(k, d)
            units["XEON"] = port * (1 - inv) / sek("XEON", d)
            bu = bench / sek("BENCH", d)
        prev_p = sum(units[k] * sek(k, d) for k in units); prev_b = bu * sek("BENCH", d)
        inv_now = 1 - units["XEON"] * sek("XEON", d) / prev_p
        inv_hist.append((d, inv_now))
    return dict(port_end=prev_p, bench_end=prev_b, total_in=total_in, twr_p=twr_p-1, twr_b=twr_b-1,
                xirr_p=xirr([(dt.date.fromisoformat(a), -b) for a, b in cfs_p] + [(dt.date.fromisoformat(dates[-1]), prev_p)]),
                xirr_b=xirr([(dt.date.fromisoformat(a), -b) for a, b in cfs_b] + [(dt.date.fromisoformat(dates[-1]), prev_b)]),
                contribs=len(contribs), invested_path=[(d, round(x,3)) for d, x in inv_hist if d in evals])

def xirr(cfs):
    t0 = cfs[0][0]
    def f(r): return sum(cf / (1 + r) ** ((d - t0).days / 365.0) for d, cf in cfs)
    lo, hi = -0.99, 5.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) > 0: lo = mid
        else: hi = mid
    return (lo + hi) / 2

res = {"window": [dates[0], dates[-1]], "n_trading_days": len(dates),
       "dial_log": {e: dict(invested=v[0], cape_pct_30y=round(v[1],1), bench_dd=round(v[2],4), cape_month_used=v[3]) for e, v in dial_log.items()},
       "A_dial_with_contributions": run(True, True), "B_static_no_dial_with_contributions": run(False, True), "C_dial_no_contributions": run(True, False)}
print(json.dumps(res, indent=1, default=str))
json.dump(res, open(os.path.join(D, "hindsight_dial.json"), "w"), indent=1, default=str)
