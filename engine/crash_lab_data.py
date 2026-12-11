#!/usr/bin/env python3
"""Fetch Crash Lab market series into the gitignored data cache; write provenance only to the repo."""
import csv
import datetime as dt
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from config import load_portfolio

import fetch_longrun as yf_fetch


def cache_dir(cfg):
    d = os.path.join(cfg["_data"], "crash_lab")
    os.makedirs(d, exist_ok=True)
    return d


def fetch_fred_csv(series_id):
    import urllib.request
    import time

    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    last_err = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=180) as resp:
                text = resp.read().decode("utf-8", errors="replace")
            if text.strip() and "observation_date" in text:
                rows = list(csv.reader(text.strip().splitlines()))
                out = {}
                for row in rows[1:]:
                    if len(row) < 2 or row[1] in ("", "."):
                        continue
                    out[row[0]] = float(row[1])
                return out, url
            last_err = f"empty or invalid body len={len(text)}"
        except Exception as e:
            last_err = str(e)
        time.sleep(4 * (attempt + 1))
    raise RuntimeError(f"FRED fetch failed for {series_id}: {last_err}")


def fetch_vix_cboe(cdir, url_template):
    """Fallback: Cboe daily VIX history (same file as live engine fear tranche)."""
    url = "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"
    r = subprocess.run(["curl", "-sL", "-m", "120", "-A", "Mozilla/5.0", url], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("Cboe VIX fetch failed")
    out = {}
    for row in list(csv.reader(r.stdout.strip().splitlines()))[1:]:
        if len(row) < 5:
            continue
        m, dd, y = row[0].split("/")
        out[f"{y}-{m}-{dd}"] = float(row[4])
    path = os.path.join(cdir, "fred_VIXCLS.csv")
    write_series(path, out)
    return out, url


def write_series(path, series):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "value"])
        for d in sorted(series):
            w.writerow([d, series[d]])


def load_series(path):
    return {r[0]: float(r[1]) for r in list(csv.reader(open(path)))[1:]}


def fetch_all(cfg, clab, force=False):
    cdir = cache_dir(cfg)
    prov = {
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cache_dir": cdir,
        "note": "Raw daily prices stay in the gitignored cache; the site ships computed backtest outputs only.",
        "series": [],
    }
    symbols = set()
    for c in clab["crashes"].values():
        for t in c["stand_in"]["tickers"]:
            symbols.add(t["symbol"])
    symbols.discard("SPY")  # always
    for sym in sorted(symbols | {"SPY", "EFA", "ACWI"}):
        fpath = os.path.join(cdir, f"yahoo_{sym}.csv")
        if force or not os.path.exists(fpath) or os.path.getsize(fpath) < 100:
            data = yf_fetch.fetch(sym, start="1995-01-01")
            if not data:
                raise RuntimeError(f"Yahoo returned no data for {sym}")
            write_series(fpath, data)
        else:
            data = load_series(fpath)
        keys = sorted(data)
        prov["series"].append(
            dict(
                id=sym,
                source="yahoo_chart",
                url=clab["data_sources"]["yahoo_chart"].format(symbol=sym),
                ticker=sym,
                first_date=keys[0],
                last_date=keys[-1],
                n_days=len(keys),
                cached_file=os.path.basename(fpath),
            )
        )

    for sid, key in (("VIXCLS", "vix"), ("DTB3", "cash")):
        fpath = os.path.join(cdir, f"fred_{sid}.csv")
        if force or not os.path.exists(fpath):
            if sid == "VIXCLS":
                try:
                    data, url = fetch_fred_csv(sid)
                    write_series(fpath, data)
                except RuntimeError:
                    data, url = fetch_vix_cboe(cdir, clab["data_sources"].get("vix_cboe_alt", ""))
            else:
                data, url = fetch_fred_csv(sid)
                write_series(fpath, data)
        else:
            data = load_series(fpath)
            url = clab["data_sources"]["vix_fred" if sid == "VIXCLS" else "cash_fred"]
        keys = sorted(data)
        prov["series"].append(
            dict(
                id=sid,
                source="fred",
                url=url,
                ticker=sid,
                first_date=keys[0],
                last_date=keys[-1],
                n_days=len(keys),
                cached_file=os.path.basename(fpath),
                units="index" if sid == "VIXCLS" else "percent_per_year",
            )
        )

    prov_path = os.path.join(cfg["_dir"], "data", "crash_lab_provenance.json")
    os.makedirs(os.path.dirname(prov_path), exist_ok=True)
    json.dump(prov, open(prov_path, "w"), indent=2)
    return prov


if __name__ == "__main__":
    import yaml

    cfg = load_portfolio(os.environ.get("OP_PORTFOLIO", "open-portfolio"))
    clab = yaml.safe_load(open(os.path.join(cfg["_dir"], "crash_lab.config.yaml")))
    fetch_all(cfg, clab, force="--force" in sys.argv)
    print("crash lab cache:", cache_dir(cfg))