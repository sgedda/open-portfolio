#!/usr/bin/env python3
"""Today's invested-share dial reading and day-one allocation preview (rulebook §5). Reproducible.
Inputs: data/valuation/dial_reading.json (from fetch_cape.py), data/volatility.json (from fetch_vol.py), data/prices_*.csv"""
import json, os, sys, csv, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fetch_cape as fc
D = os.environ.get("OP_DATA_DIR", os.path.expanduser("~/.cache/open-portfolio/open-portfolio"))
CAPITAL = 1_000_000
TR = [(1.0, 0.15), (1.5, 0.20), (2.0, 0.25)]
# id, role, target weight (of total NAV), cap
U = [("IWDA","core",20,32),("CNDX","core",10,16),("EIMI","core",8,13),("VVSM","satellite",12,19),("COPX","satellite",5,8),
     ("REMX","satellite",4,6),("HEAL","satellite",7,11),("BTCW","satellite",8,12),("SGLD","satellite",7,11),("NDIA","satellite",7,11)]
# Day one: invest exactly the dial share, split by relative strategy weights. Drop tranches (rulebook §4) may add on top from the reserve.

cape = json.load(open(os.path.join(D, "valuation", "dial_reading.json")))
vj = json.load(open(os.path.join(D, "volatility.json"))); v = vj["instruments"]
pct = cape["percentile_30y_completed_month"]
bench_dd = -v["BENCH"]["drawdown_from_52w_high"]
base = fc.dial_base(pct); boost = fc.dd_boost(bench_dd)
invested_dial = min(fc.MAX_INV, max(fc.MIN_INV, base + boost))
R = 1 - invested_dial     # reserve target = 100% - dial

out = {"cape_month": cape["latest_completed_month"], "cape": cape["cape_completed_month"], "cape_pct_30y": pct,
       "valuation_base_invested": base, "benchmark_drawdown_52w": bench_dd, "drawdown_boost": boost, "invested_dial_target": invested_dial,
       "reserve_target": R}
rows = []; tot = 0
for iid, role, tw, cap in U:
    r = v[iid]; dd = -r["drawdown_from_52w_high"]; trig = r["trigger"]
    hits = [m for m, s in TR if dd >= trig * m]
    sw = tw * invested_dial / 0.88                     # dial-scaled target
    day = min(cap, sw)
    tot += day
    rows.append(dict(id=iid, role=role, target=tw, cap=cap, scaled_target=sw, trigger=trig, dd=dd, tranches=len(hits), day_one=day))
res = 100 - tot
out["rows"] = rows; out["day_one_invested"] = tot; out["day_one_reserve"] = res
json.dump(out, open(os.path.join(D, "dial_dayone.json"), "w"), indent=1)
print(f"CAPE ({out['cape_month']}): {out['cape']:.2f}; 30y percentile {pct:.1f} -> valuation base {base:.0%}")
print(f"benchmark drawdown from 52w high: {bench_dd:.2%} -> boost {boost:.0%}")
print(f"DIAL invested target {invested_dial:.0%}; reserve target {R:.0%}")
print("\n| ID | Role | Target (of NAV) | Dial-scaled target | Trigger | Drawdown now | Tranches already crossed | Day-one weight | SEK (of 1,000,000) |")
print("|---|---|---|---|---|---|---|---|---|")
for r in rows:
    print(f"| {r['id']} | {r['role']} | {r['target']} % | {r['scaled_target']:.2f} % | {r['trigger']:.1%} | {r['dd']:.1%} | {r['tranches']} | {r['day_one']:.2f} % | {CAPITAL*r['day_one']/100:,.0f} |")
print(f"| XEON (reserve) | reserve | {R*100:.0f} % (dial) | – | – | – | – | {res:.2f} % | {CAPITAL*res/100:,.0f} |")
print(f"\nDay-one invested {tot:.2f}% ; reserve {res:.2f}%")
