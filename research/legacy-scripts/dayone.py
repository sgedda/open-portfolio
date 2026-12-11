#!/usr/bin/env python3
"""Day-one allocation PREVIEW using latest available closes in data/volatility.json (will be recomputed on launch day). Rulebook sec. 7."""
import json, os, subprocess
HERE=os.path.dirname(os.path.abspath(__file__)); D=os.environ.get("OP_DATA_DIR", os.path.expanduser("~/.cache/open-portfolio/open-portfolio"))
v=json.load(open(os.path.join(D,"volatility.json")))["instruments"]
CAPITAL=1_000_000
TR=[(1.0,0.15),(1.5,0.20),(2.0,0.25)]   # (trigger multiple, tranche size as share of target weight)
# id, role, target, cap
U=[("IWDA","core",20,32),("CNDX","core",10,16),("EIMI","core",8,13),("VVSM","satellite",12,19),("COPX","satellite",5,8),("REMX","satellite",4,6),
   ("HEAL","satellite",7,11),("BTCW","satellite",8,12),("SGLD","satellite",7,11),("NDIA","satellite",7,11)]
rows=[];tot=0
for i,role,tw,cap in U:
    r=v[i]; dd=-r["drawdown_from_52w_high"]; trig=r["trigger"]
    hit=[(m,s) for m,s in TR if dd>=trig*m]
    base=tw if role=="core" else tw*0.5
    extra=tw*sum(s for _,s in hit)
    start=min(cap,base+extra); tot+=start
    rows.append((i,role,tw,cap,r["vol_1y"],trig,dd,len(hit),start))
res=100-tot
print("| ID | Role | Target % | Cap % | 1y vol | Trigger | Drawdown now | Tranches hit | Day-one weight % |\n|---|---|---|---|---|---|---|---|---|")
for i,role,tw,cap,vol,trig,dd,n,s in rows:
    print(f"| {i} | {role} | {tw} | {cap} | {vol*100:.1f}% | {trig*100:.1f}% | {dd*100:.1f}% | {n} | {s:.2f} |")
print(f"| XEON (reserve) | reserve | 12 | – | – | – | – | – | {res:.2f} |")
print(f"\ninvested {tot:.2f}%, reserve+launch dry powder {res:.2f}% (target reserve 12%, launch dry powder {res-12:.2f}%)")
print(f"SEK at {CAPITAL:,}: invested {CAPITAL*tot/100:,.0f}; XEON {CAPITAL*res/100:,.0f}")
