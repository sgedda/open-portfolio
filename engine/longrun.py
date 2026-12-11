#!/usr/bin/env python3
"""Multi-decade ROBUSTNESS test of the trend-filter variants (research tool; NOT an optimizer, NOT a track record).

Uses the v2.1 engine (engine.py) with free, real, long-history proxies for each sleeve (see PROXIES) in USD, windows around crashes/recoveries/bull markets,
and compares trend-filter variants A (none), B (T2/T3/fear need price > 200d MA), C (every tranche + satellite deployment filtered, v2.0 rule), D (T2/T3/fear > 50d MA).
Simplifications (documented in longrun-trend-test.md): USD ETF/index proxies (adjusted close = total return where available); one US-CAPE (Shiller) dial for all regions;
overflow sleeve proxied by ^RUT (price index); XEON proxied by the 13-week T-bill yield (^IRX) accrual; benchmark = MSCI ACWI price index (understates total return ~2 %/yr);
sleeves without data for a whole window are dropped and the remaining weights renormalised.   Output: <data cache>/longrun/results.json (+ markdown via cli)."""
import os, sys, json, csv, copy, math, statistics, datetime as dt, bisect
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engine as E
from fetch_longrun import fetch
D = E.D; LR = os.path.join(D, "longrun"); os.makedirs(LR, exist_ok=True)
PROXIES = {   # sleeve id -> (yahoo symbols, description)
    "CSPX": (["^SP500TR"], "S&P 500 Total Return index"), "CNDX": (["QQQ"], "Invesco QQQ (Nasdaq-100), adj. close"),
    "EUNK": (["EWG", "EWU"], "50/50 daily-rebalanced iShares MSCI Germany + United Kingdom ETFs (Europe proxy), adj. close"),
    "IJPA": (["EWJ"], "iShares MSCI Japan ETF, adj. close"), "EIMI": (["EEM"], "iShares MSCI Emerging Markets ETF, adj. close"),
    "NDIA": (["EPI"], "WisdomTree India Earnings ETF, adj. close"), "VVSM": (["^SOX"], "PHLX Semiconductor index (price)"),
    "GRID": (["XLU"], "Utilities Select Sector SPDR (power/grid proxy, weak), adj. close"), "VPN": (["VGSIX"], "Vanguard REIT Index fund (data-centre REIT proxy, weak), adj. close"),
    "NUKL": (["URA"], "Global X Uranium ETF, adj. close"), "COPX": (["XLB"], "Materials Select Sector SPDR (copper/rare-earth miners proxy, weak), adj. close"),
    "HEAL": (["XLV"], "Health Care Select Sector SPDR, adj. close"), "BTCW": (["BTC-USD"], "Bitcoin spot (Yahoo BTC-USD)"),
    "SGLD": (["GC=F", "GLD"], "Gold: COMEX front-month futures to 2004-11-18 (continuous, unadjusted roll), then SPDR Gold Shares ETF chained"),
    "SMALL": (["^RUT"], "Russell 2000 price index (overflow small-cap proxy)"), "XEON": (["^IRX"], "13-week T-bill yield accrual (cash proxy)"),
    "BENCH": (["^892400-USD-STRD"], "MSCI ACWI price index (USD, Yahoo STRD)")}
WINDOWS = [  # name, start, end, note
    ("W1 dot-com crash + recovery", "2000-03-27", "2005-12-30"), ("W2 GFC crash + recovery", "2007-10-01", "2013-12-31"),
    ("W3 calm bull 2013-19", "2013-04-01", "2019-12-31"), ("W4 Covid V-crash + boom", "2020-01-02", "2021-12-31"),
    ("W5 2022 rate-shock bear", "2021-11-01", "2023-12-29"), ("W6 AI-boom bull", "2023-01-03", None),
    ("W7 BTC era", "2015-10-01", None), ("W8 full 2001-10 on", "2001-10-01", None)]
VARIANTS = ["A", "B", "C", "D"]

def load_series():
    man = {}; S = {}
    for sym in sorted({s for v, _ in PROXIES.values() for s in v}):
        f = os.path.join(LR, "px_" + sym.replace("^", "_").replace("=", "_") + ".csv")
        if not os.path.exists(f):
            d = fetch(sym); t = dt.datetime.now().astimezone().isoformat(timespec="seconds")
            with open(f, "w", newline="") as fh:
                w = csv.writer(fh); w.writerow(["date", "adjclose"]); w.writerows(sorted(d.items()))
            man[sym] = t
        S[sym] = {r[0]: float(r[1]) for r in list(csv.reader(open(f)))[1:]}
    mf = os.path.join(LR, "manifest.json")
    old = json.load(open(mf)) if os.path.exists(mf) else {}; old.update(man); json.dump(old, open(mf, "w"), indent=1)
    return S

def chain(a, b, cut):  # a until cut, then b scaled to a's level at cut (return-chained)
    ka = sorted(k for k in a if k <= cut); kb = [k for k in sorted(b) if k > cut]
    lvl = a[ka[-1]] / b[max(k for k in b if k <= cut)]; out = {k: a[k] for k in ka}
    out.update({k: b[k] * lvl for k in kb}); return out

def build_proxies(S):
    P = {}
    P["CSPX"] = S["^SP500TR"]; P["CNDX"] = S["QQQ"]; P["IJPA"] = S["EWJ"]; P["EIMI"] = S["EEM"]; P["NDIA"] = S["EPI"]; P["VVSM"] = S["^SOX"]
    P["GRID"] = S["XLU"]; P["VPN"] = S["VGSIX"]; P["NUKL"] = S["URA"]; P["COPX"] = S["XLB"]; P["HEAL"] = S["XLV"]; P["BTCW"] = S["BTC-USD"]
    P["SMALL"] = S["^RUT"]; P["BENCH"] = S["^892400-USD-STRD"]; P["SGLD"] = chain(S["GC=F"], S["GLD"], "2004-11-18")
    g, u = S["EWG"], S["EWU"]; ks = sorted(set(g) & set(u)); idx = {ks[0]: 100.0}
    for a, b in zip(ks, ks[1:]): idx[b] = idx[a] * (1 + 0.5 * (g[b] / g[a] - 1) + 0.5 * (u[b] / u[a] - 1))
    P["EUNK"] = idx
    irx = S["^IRX"]; ks = sorted(irx); c = {ks[0]: 100.0}
    for a, b in zip(ks, ks[1:]):
        days = (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days; c[b] = c[a] * (1 + irx[a] / 100 * days / 360)
    P["XEON"] = c
    return P

class LREnv(E.Env):
    def __init__(self, P, cal):
        self.P = {}; self.ccy = {}
        for i, s in P.items():
            ks = sorted(s); first = ks[0]; out = {}; j = 0; last = None
            for d in cal:
                if d < first: continue
                while j < len(ks) and ks[j] <= d: last = s[ks[j]]; j += 1
                out[d] = last
            self.P[i] = out; self.ccy[i] = "USD"
        self.sorted = {i: sorted(p) for i, p in self.P.items()}
        self.US_pct, self.cape_month = self._us(); self.vix = {}
        for r in list(csv.reader(open(os.path.join(D, "fear", "VIX_History.csv"))))[1:]:
            m, dd, y = r[0].split("/"); self.vix[f"{y}-{m}-{dd}"] = float(r[4])
        self.vix_dates = sorted(self.vix)
    def sek(self, i, d): return self.P[i][d]          # everything in USD

def make_design(env, start, with_btc=True):
    base = copy.deepcopy(E.V3); ok_before = (dt.date.fromisoformat(start) - dt.timedelta(days=372)).isoformat()
    inst = [x for x in base["inst"] if x["id"] in env.P and min(env.P[x["id"]]) <= ok_before and (with_btc or x["id"] != "BTCW")]
    dropped = [x["id"] for x in base["inst"] if x["id"] not in {y["id"] for y in inst}]
    base["inst"] = inst; base["mix_total"] = sum(x["w"] for x in inst)
    present = {x["id"] for x in inst}
    base["group_caps"] = [((m if m == "SAT" else [i for i in m if i in present]), c) for m, c in base["group_caps"]]
    base["overflow"] = [dict(id="SMALL", grp="US", cap=0.30)]
    allg = ["US", "EU", "JP", "EM", "IN", "ALLC", "USSV", "DMSV", "DXSV"]
    base["grp_pct"] = lambda us: {g: us for g in allg}
    return base, dropped

def metrics(daily, first, last, key):  # key 1 = portfolio, 2 = benchmark
    r = [x[key] for x in daily]; idx = [1.0]
    for v in r: idx.append(idx[-1] * (1 + v))
    dates = [first] + [x[0] for x in daily]
    yrs = (dt.date.fromisoformat(dates[-1]) - dt.date.fromisoformat(dates[0])).days / 365.25
    twr = idx[-1] - 1; cagr = idx[-1] ** (1 / yrs) - 1 if yrs > 0 else 0.0
    vol = statistics.stdev(r) * math.sqrt(252); peak = 0; mdd = 0; pk_i = 0; tr_i = 0; cur_pk = 0
    for i, v in enumerate(idx):
        if v > idx[cur_pk]: cur_pk = i
        dd = v / idx[cur_pk] - 1
        if dd < mdd: mdd = dd; pk_i = cur_pk; tr_i = i
    rec = None
    for i in range(tr_i, len(idx)):
        if idx[i] >= idx[pk_i]: rec = i; break
    ttr = (rec - tr_i) if rec is not None else None       # trading days trough -> recovery of previous peak
    # longest time under water (trading days)
    longest = 0; run = 0; pk = idx[0]
    for v in idx:
        if v >= pk: pk = v; run = 0
        else: run += 1; longest = max(longest, run)
    return dict(twr=twr, cagr=cagr, vol=vol, mdd=mdd, peak=dates[pk_i], trough=dates[tr_i], days_trough_to_recovery=ttr, recovered=rec is not None, longest_underwater_days=longest, years=yrs)

def run_all(only=None, with_btc_options=(True, False), park=True):
    S = load_series(); P = build_proxies(S)
    cal = sorted(S["^SP500TR"]); env = LREnv(P, cal); last = min(max(env.P["BENCH"]), max(env.P["CSPX"]))
    res = []
    for name, start, end in WINDOWS:
        if only and only not in name: continue
        end = end or last
        for with_btc in with_btc_options:
            design, dropped = make_design(env, start, with_btc)
            if not with_btc and "BTCW" in dropped and ("BTCW" in [x["id"] for x in E.V3["inst"]]) and min(env.P["BTCW"]) > (dt.date.fromisoformat(start) - dt.timedelta(days=372)).isoformat(): continue  # BTC not available anyway: skip duplicate
            for v in VARIANTS:
                r, tr, dates = E.run(design, env, start, end, park_contributions=park, rebal_full=True, trend=v, want_daily=True)
                m = metrics(r["daily"], dates[0], dates[-1], 1); b = metrics(r["daily"], dates[0], dates[-1], 2)
                res.append(dict(window=name, start=dates[0], end=dates[-1], btc=with_btc, variant=v, dropped=dropped, sleeves=[x["id"] for x in design["inst"]],
                                port=m, bench=b, excess_cagr=m["cagr"] - b["cagr"], n_trades=r["n_trades"], risk_share_end=r["risk_asset_share_end"]))
                print(f"{name[:28]:28s} btc={int(with_btc)} {v}  CAGR {100*m['cagr']:6.2f}%  vol {100*m['vol']:5.1f}%  MDD {100*m['mdd']:6.1f}%  bench CAGR {100*b['cagr']:6.2f}% MDD {100*b['mdd']:6.1f}%  trades {r['n_trades']}", flush=True)
    return res

if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    res = run_all(only)
    json.dump(res, open(os.path.join(LR, "results%s.json" % ("_" + only.replace(" ", "_") if only else "")), "w"), indent=1, default=str)
