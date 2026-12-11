#!/usr/bin/env python3
"""Hindsight ablation of the edge additions (same engine, same window). Output data/ablation_v3.json"""
import os, sys, copy, json, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engine as E
ids = sorted({x["id"] for x in E.V3["inst"]} | {o["id"] for o in E.V3["overflow"]} | {"BENCH", "XEON", "VVSM", "GRID", "VPN"})
env = E.Env(ids); last = max(env.P["BENCH"]); start = str(dt.date.fromisoformat(last) - dt.timedelta(days=365))
res = {}
def go(name, d):
    r, tr, _ = E.run(d, env, start, last); res[name] = dict(twr=r["twr"], xirr=r["xirr"], mdd=r["max_drawdown_portfolio"], end=r["end_value_sek"], trades=r["n_trades"])
go("v2 base (no edge additions)", E.V2)
go("v2+ all (fear + rebalance + uranium in AI)", E.V3)
a = copy.deepcopy(E.V3); a["fear"] = None; go("v2+ without fear tranche", a)
b = copy.deepcopy(E.V3); b["rebal"] = None; go("v2+ without rebalancing rule", b)
c = copy.deepcopy(E.V2); c["fear"] = E.V3["fear"]; c["rebal"] = E.V3["rebal"]; go("v2 base + fear + rebalance (no uranium)", c)
json.dump(res, open(os.path.join(E.D, "ablation_v3.json"), "w"), indent=1)
for k, v in res.items(): print("%-45s TWR %.2f%% XIRR %.2f%% MDD %.1f%% end %d trades %d" % (k, 100*v["twr"], 100*v["xirr"], 100*v["mdd"], v["end"], v["trades"]))
