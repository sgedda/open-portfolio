#!/usr/bin/env python3
"""One-off: refresh portfolios/open-portfolio/data/indicator_episode_history.json from live FRED/Yahoo."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from config import load_portfolio
from indicator_math import levels_by_calendar_month
from indicators import fetch_fred, fetch_yahoo_daily_chunked, sorted_series


def monthly_last(daily):
    by_m = levels_by_calendar_month(sorted_series(daily))
    return [{"date": ym, "value": round(v, 4)} for ym, v in sorted(by_m.items())]


def main():
    cfg = load_portfolio("open-portfolio")
    out: dict = {}
    wilshire, _, _ = fetch_fred("WILL5000PR")
    gdp, _, _ = fetch_fred("GDP")
    # Buffett: align Wilshire with quarterly GDP via monthly last observation
    wil_m = levels_by_calendar_month(sorted_series(wilshire))
    gdp_m = levels_by_calendar_month(sorted_series(gdp))
    buff = []
    for ym in sorted(wil_m):
        if ym in gdp_m and gdp_m[ym]:
            buff.append({"date": ym, "value": round(100.0 * wil_m[ym] / gdp_m[ym], 4)})
    out["us-buffett"] = buff
    out["buffett_indicator"] = buff

    copper, _, _ = fetch_yahoo_daily_chunked("HG=F", start_year=2000)
    gold, _, _ = fetch_yahoo_daily_chunked("GC=F", start_year=2000)
    cm = levels_by_calendar_month(sorted_series(copper))
    gm = levels_by_calendar_month(sorted_series(gold))
    cg = []
    for ym in sorted(cm):
        if ym in gm and gm[ym]:
            cg.append({"date": ym, "value": round(cm[ym] / gm[ym], 6)})
    out["copper-gold"] = cg

    for slug, yf in [("brent-oil", "BZ=F"), ("wti-oil", "CL=F")]:
        d, _, _ = fetch_yahoo_daily_chunked(yf, start_year=2000)
        out[slug] = monthly_last(d)

    path = os.path.join(cfg["_dir"], "data", "indicator_episode_history.json")
    json.dump(out, open(path, "w"), indent=2)
    print("wrote", path, "keys", list(out.keys()))


if __name__ == "__main__":
    main()