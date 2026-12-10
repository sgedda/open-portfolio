#!/usr/bin/env python3
"""Fetch REAL daily prices (Yahoo Finance chart API, Xetra EUR listings) and compute 1y annualised volatility
and drawdown trigger levels per the Open Portfolio rulebook (rulebook.md section 4).
Outputs: ../data/prices_<symbol>.csv, ../data/volatility.json
All timestamps Europe/Stockholm."""
import json, math, subprocess, csv, os, sys, datetime as dt, statistics
from zoneinfo import ZoneInfo
TZ = ZoneInfo("Europe/Stockholm")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from config import load_portfolio, instruments
_CFG = load_portfolio(os.environ.get("OP_PORTFOLIO") or "open-portfolio")
DATA = _CFG["_data"]; os.makedirs(DATA, exist_ok=True)
BASE_DROP = _CFG["drop_buying"]["base_drop"]; FLOOR = _CFG["drop_buying"]["trigger_floor"]; CAP = _CFG["drop_buying"]["trigger_cap"]
UNIVERSE = [(k, v.get("name", k), v["yahoo_symbol"]) for k, v in instruments(_CFG).items()]   # from portfolio.config.yaml
def fetch(sym):
    url=f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d&events=div,splits"
    raw=subprocess.run(["curl","-s","-m","40","-A","Mozilla/5.0",url],capture_output=True,text=True).stdout
    j=json.loads(raw)["chart"]["result"][0]
    ts=j["timestamp"]; cl=j["indicators"]["quote"][0]["close"]
    rows=[(dt.datetime.fromtimestamp(t,TZ).date(),c) for t,c in zip(ts,cl) if c is not None]
    return j["meta"], rows
def sma(vals,n): return sum(vals[-n:])/n if len(vals)>=n else None
out={"source":"Yahoo Finance chart API (query1.finance.yahoo.com/v8/finance/chart), daily close, range=2y, Xetra EUR listings",
     "fetched_at":dt.datetime.now(TZ).isoformat(timespec="seconds"),"params":{"base_drop":BASE_DROP,"floor":FLOOR,"cap":CAP},"instruments":{}}
CUTOFF=None   # all series are cut at the benchmark's last available close, so every instrument is valued on the same date
for iid,name,sym in UNIVERSE:
    try:
        meta,rows=fetch(sym)
        rows=[(d,c) for d,c in rows if d<dt.datetime.now(TZ).date()]   # drop today's (still trading / incomplete) session
        if iid=="BENCH": CUTOFF=rows[-1][0]
        if CUTOFF: rows=[(d,c) for d,c in rows if d<=CUTOFF]
    except Exception as e:
        out["instruments"][iid]={"name":name,"symbol":sym,"error":str(e)}; continue
    last=rows[-1][0]; start=last-dt.timedelta(days=365)
    yr=[(d,c) for d,c in rows if d>=start]
    with open(os.path.join(DATA,f"prices_{sym}.csv"),"w",newline="") as f:
        w=csv.writer(f); w.writerow(["date","close_"+meta.get("currency","")]); w.writerows(rows)
    cl=[c for _,c in yr]
    rets=[math.log(cl[i]/cl[i-1]) for i in range(1,len(cl))]
    vol=statistics.stdev(rets)*math.sqrt(252)
    allc=[c for _,c in rows]
    out["instruments"][iid]={"name":name,"symbol":sym,"currency":meta.get("currency"),"exchange":meta.get("fullExchangeName"),
      "n_prices_1y":len(cl),"first_date_1y":str(yr[0][0]),"last_date":str(last),"last_close":cl[-1],
      "vol_1y":vol,"high_52w":max(cl),"drawdown_from_52w_high":cl[-1]/max(cl)-1,"sma200":sma(allc,200),
      "max_abs_daily_logret":max(abs(x) for x in rets),"stale_days_zero_return":sum(1 for x in rets if x==0),
      "price_gaps_over_5d":sum(1 for i in range(1,len(yr)) if (yr[i][0]-yr[i-1][0]).days>5)}
bv=out["instruments"].get("BENCH",{}).get("vol_1y")
for iid,r in out["instruments"].items():
    if "vol_1y" not in r or not bv: continue
    r["vol_ratio"]=r["vol_1y"]/bv
    t=min(CAP,max(FLOOR,BASE_DROP*r["vol_ratio"])); r["trigger"]=t
    r["trigger_levels"]={k:t*m for k,m in (("T1",1.0),("T2",1.5),("T3",2.0))}
    r["trigger_prices"]={k:r["high_52w"]*(1-v) for k,v in r["trigger_levels"].items()}
# Check: BTCW is a USD listing (LSE) - also compute vol of the EUR-converted series (EURUSD=X same-date close)
try:
    _,fx=fetch("EURUSD=X"); fxm={d:c for d,c in fx}
    _,bt=fetch("BTCW.L"); bt=[(d,c) for d,c in bt if d<=CUTOFF]; last=bt[-1][0]; y=[(d,c/fxm[d]) for d,c in bt if d>=last-dt.timedelta(days=365) and d in fxm]
    rr=[math.log(y[i][1]/y[i-1][1]) for i in range(1,len(y))]
    out["instruments"]["BTCW"]["vol_1y_eur_converted_check"]=statistics.stdev(rr)*math.sqrt(252)
except Exception as e: out["instruments"]["BTCW"]["eur_check_error"]=str(e)
# FX reference
try:
    meta,rows=fetch("EURSEK=X"); out["fx_eursek_last"]={"date":str(rows[-1][0]),"rate":rows[-1][1]}
except Exception as e: out["fx_eursek_last"]={"error":str(e)}
json.dump(out,open(os.path.join(DATA,"volatility.json"),"w"),indent=1)
print(json.dumps({k:{kk:(round(vv,4) if isinstance(vv,float) else vv) for kk,vv in v.items() if kk in("symbol","last_date","last_close","n_prices_1y","vol_1y","vol_ratio","trigger","high_52w","drawdown_from_52w_high","error","price_gaps_over_5d")} for k,v in out["instruments"].items()},indent=0))
print(out["fx_eursek_last"], out["fetched_at"])
