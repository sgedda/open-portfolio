#!/usr/bin/env python3
"""1-year correlation matrix (daily returns in SEK, trailing 252 common trading days to the last common close) of the volatility-harvest basket + core.
Source: Yahoo closes (data/prices_*.csv) and Yahoo FX. Caveat: BTCW trades in London (USD), others on Xetra - closing times differ, which biases cross-correlations towards zero a little.
Output: data/correlation_1y.csv / .json  and a markdown table printed."""
import os, sys, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engine as E
ids = ["BENCH", "CSPX", "EIMI", "NDIA", "VVSM", "GRID", "VPN", "NUKL", "COPX", "HEAL", "BTCW", "SGLD"]
env = E.Env(ids)
dates = sorted(d for d in env.P["BENCH"] if all(d in env.P[i] for i in ids))[-253:]
M = np.array([[env.sek(i, d) for i in ids] for d in dates]); R = np.diff(np.log(M), axis=0); C = np.corrcoef(R.T)
Rw = np.diff(np.log(M[::5]), axis=0); Cw = np.corrcoef(Rw.T)
import csv
csv.writer(open(os.path.join(E.D, "correlation_1y.csv"), "w", newline="")).writerows([[""] + ids] + [[ids[a]] + [round(C[a][b], 2) for b in range(len(ids))] for a in range(len(ids))])
json.dump(dict(window=[dates[0], dates[-1]], n_returns=len(R), ids=ids, daily=C.round(3).tolist(), weekly_5d=Cw.round(3).tolist()), open(os.path.join(E.D, "correlation_1y.json"), "w"))
print("window", dates[0], dates[-1], "n daily returns", len(R))
print("| |" + "|".join(ids) + "|"); print("|---" * (len(ids) + 1) + "|")
for a in range(len(ids)): print("|" + ids[a] + "|" + "|".join("%.2f" % C[a][b] for b in range(len(ids))) + "|")
print("weekly (5-day) correlations, key pairs:")
ix = {k: n for n, k in enumerate(ids)}
for a, b in [("BTCW","SGLD"),("BTCW","EIMI"),("BTCW","VVSM"),("SGLD","EIMI"),("SGLD","VVSM"),("EIMI","VVSM"),("EIMI","NDIA"),("VVSM","GRID")]: print(a, b, "daily %.2f weekly %.2f" % (C[ix[a]][ix[b]], Cw[ix[a]][ix[b]]))
