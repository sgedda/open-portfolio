#!/usr/bin/env python3
"""Turns <data cache>/longrun/results.json into portfolios/<name>/longrun-trend-test.md tables + robustness statistics (no optimisation)."""
import json, os, sys, statistics
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
D = os.environ.get("OP_DATA_DIR", os.path.expanduser("~/.cache/open-portfolio/open-portfolio"))
R = json.load(open(os.path.join(D, "longrun", "results.json")))
INST = os.path.join(HERE, "..", "portfolios", "open-portfolio")
def key(x): return (x["window"], "BTCW" in x["sleeves"])
groups = {}
for x in R: groups.setdefault(key(x), {})[x["variant"]] = x
# independent windows used for robustness statistics (no BTC variants, no overlapping W7/W8)
INDEP = ["W1", "W2", "W3", "W4", "W5", "W6"]
def sel(prefixes, btc):
    return [(k, g) for k, g in groups.items() if k[0][:2] in prefixes and k[1] == btc]
stats = {}
for v in "ABCD":
    dc, dm, dv, regret_c, regret_m = [], [], [], [], []
    for k, g in sel(INDEP, False):
        a = g["A"]["port"]; x = g[v]["port"]
        dc.append(100 * (x["cagr"] - a["cagr"])); dm.append(100 * (x["mdd"] - a["mdd"])); dv.append(100 * (x["vol"] - a["vol"]))
        regret_c.append(100 * (max(g[u]["port"]["cagr"] for u in "ABCD") - x["cagr"])); regret_m.append(100 * (x["mdd"] and (x["mdd"] - max(g[u]["port"]["mdd"] for u in "ABCD")) * -1))
    stats[v] = dict(n=len(dc), mean_dcagr=statistics.mean(dc), worst_dcagr=min(dc), mean_dmdd=statistics.mean(dm), worst_dmdd=min(dm), mean_dvol=statistics.mean(dv),
                    max_regret_cagr=max(regret_c), mean_regret_cagr=statistics.mean(regret_c), max_regret_mdd=max(regret_m), mean_regret_mdd=statistics.mean(regret_m))
json.dump(dict(stats=stats, results=[{k: v for k, v in x.items()} for x in R]), open(os.path.join(INST, "data", "longrun_results.json"), "w"), indent=1)
def f(x, d=1): return f"{100*x:.{d}f}"
rows = []
for (w, btc), g in groups.items():
    a = g["A"]
    for v in "ABCD":
        x = g[v]; p = x["port"]; b = x["bench"]
        rows.append(f"| {w} | {'yes' if btc else 'no'} | {v} | {f(p['cagr'],2)} | {f(p['vol'])} | {f(p['mdd'])} | {p['days_trough_to_recovery'] if p['recovered'] else 'not yet'} | {f(p['cagr']-b['cagr'],2)} | {f(b['cagr'],2)} / {f(b['mdd'])} |")
open(os.path.join(D, "longrun", "table_rows.md"), "w").write("\n".join(rows))


import datetime as dt
man = json.load(open(os.path.join(D, "longrun", "manifest.json")))
def mtime(rel): return dt.datetime.fromtimestamp(os.path.getmtime(os.path.join(D, rel))).astimezone().isoformat(timespec="seconds")
srcs = []
from longrun import PROXIES
for sid, (syms, desc) in PROXIES.items(): srcs.append(f"| {sid} | {desc} | {', '.join(syms)} | {', '.join(man.get(x, 'n/a')[:16] for x in syms)} |")
wins = []
for (w, btc), g in groups.items():
    x = g["A"]; wins.append(f"| {w} | {'with BTC' if btc else 'no BTC'} | {x['start']} → {x['end']} | {', '.join(x['sleeves'])} | {', '.join(x['dropped']) or '–'} |")
st = ["| Variant | Mean Δ CAGR vs A (pp) | Worst Δ CAGR (pp) | Mean Δ max-DD (pp) | Worst Δ max-DD (pp) | Mean Δ vol (pp) | Max regret CAGR (pp) | Max regret max-DD (pp) |", "|---|---|---|---|---|---|---|---|"]
for v in "ABCD":
    t = stats[v]; st.append(f"| {v} | {t['mean_dcagr']:+.2f} | {t['worst_dcagr']:+.2f} | {t['mean_dmdd']:+.2f} | {t['worst_dmdd']:+.2f} | {t['mean_dvol']:+.2f} | {t['max_regret_cagr']:.2f} | {t['max_regret_mdd']:.2f} |")
md = open(os.path.join(HERE, "longrun_template.md")).read()
md = md.replace("{{ROWS}}", "\n".join(rows)).replace("{{SOURCES}}", "\n".join(srcs)).replace("{{WINDOWS}}", "\n".join(wins)).replace("{{STATS}}", "\n".join(st))
md = md.replace("{{SHILLER}}", mtime("valuation/shiller_ie_data.xls")).replace("{{VIX}}", mtime("fear/VIX_History.csv")).replace("{{GENERATED}}", dt.datetime.now().astimezone().isoformat(timespec="seconds"))
open(os.path.join(INST, "longrun-trend-test.md"), "w").write(md)
print("wrote longrun-trend-test.md"); print(json.dumps({v: {k: round(x, 2) for k, x in stats[v].items()} for v in stats}))
