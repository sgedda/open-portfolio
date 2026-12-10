#!/usr/bin/env python3
"""Illustration only (NOT a track record): trailing-1y behaviour of the v1 target mix, using the same real price files as fetch_vol.py.
Static target weights, rebalanced daily, EUR Xetra closes (BTCW in USD, FX ignored), common dates only. No costs."""
import csv, json, math, os, statistics, datetime as dt
HERE=os.path.dirname(os.path.abspath(__file__)); D=os.environ.get("OP_DATA_DIR", os.path.expanduser("~/.cache/open-portfolio/open-portfolio"))
vj=json.load(open(os.path.join(D,"volatility.json")))
W={"IWDA":20,"CNDX":10,"EIMI":8,"VVSM":12,"COPX":5,"REMX":4,"HEAL":7,"BTCW":8,"SGLD":7,"NDIA":7,"XEON":12}
def load(sym): return {r[0]:float(r[1]) for r in list(csv.reader(open(os.path.join(D,f"prices_{sym}.csv"))))[1:]}
P={k:load(vj["instruments"][k]["symbol"]) for k in list(W)+["BENCH"]}
last=max(P["BENCH"]); start=str(dt.date.fromisoformat(last)-dt.timedelta(days=365))
dates=sorted(d for d in P["BENCH"] if d>=start and all(d in P[k] for k in P))
def stats(rets):
    nav=[1];[nav.append(nav[-1]*(1+r)) for r in rets]
    peak=0;mdd=0
    for v in nav: peak=max(peak,v); mdd=min(mdd,v/peak-1)
    return nav[-1]-1, statistics.stdev(rets)*math.sqrt(252), mdd
pr=[sum(W[k]/100*(P[k][dates[i]]/P[k][dates[i-1]]-1) for k in W) for i in range(1,len(dates))]
br=[P["BENCH"][dates[i]]/P["BENCH"][dates[i-1]]-1 for i in range(1,len(dates))]
res={"window":[dates[0],dates[-1]],"n":len(dates),"portfolio":stats(pr),"benchmark":stats(br)}
# per-instrument 1y return
res["inst_return_1y"]={k:P[k][dates[-1]]/P[k][dates[0]]-1 for k in P}
# correlation of portfolio daily with benchmark
mp,mb=statistics.mean(pr),statistics.mean(br)
cov=sum((a-mp)*(b-mb) for a,b in zip(pr,br))/(len(pr)-1)
res["beta_to_bench"]=cov/statistics.variance(br); res["corr"]=cov/(statistics.stdev(pr)*statistics.stdev(br))
print(json.dumps(res,indent=1)); json.dump(res,open(os.path.join(D,"portfolio_illustration.json"),"w"),indent=1)
