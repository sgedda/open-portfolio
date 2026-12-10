#!/usr/bin/env python3
"""Fetch per-region CAPE readings (rulebook §5).
 PRIMARY (non-US regions): Portfolio Lab 'Global CAPE' page (https://www.portfoliolab.app/tools/global-cape-valuations). The page states the data are
   Research Affiliates' CAPE (52 markets) and gives, for each market, CAPE, the percentile of the current CAPE within that market's own history, the
   historical median and min-max range. It is a free web page, robots.txt allows it; it is a THIRD-PARTY republication of Research Affiliates data
   (no licence text found) -> only derived readings are used/published; raw HTML is stored locally for audit.
 CROSS-CHECK: Siblis Research 'CAPE ratios by country' (https://siblisresearch.com/data/cape-ratios-by-country/): current CAPE per country + year-end history
   for 10 markets (a different CAPE methodology; levels differ from Research Affiliates', so only the direction is compared).
 US: Shiller (scripts/fetch_cape.py) is used for the US sleeve; Research Affiliates 'US Large' is shown as a cross-check.
Output: data/valuation/regional/regional_cape.csv + regional_reading.json"""
import re, json, csv, os, subprocess, datetime as dt
from zoneinfo import ZoneInfo
TZ = ZoneInfo("Europe/Stockholm")
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(os.environ.get("OP_DATA_DIR", os.path.expanduser("~/.cache/open-portfolio/open-portfolio")), "valuation", "regional"); os.makedirs(D, exist_ok=True)
def get(url, out):
    subprocess.run(["curl", "-sL", "-m", "60", "-A", "Mozilla/5.0", url, "-o", os.path.join(D, out)], check=True)
    return open(os.path.join(D, out), errors="ignore").read()
def flat(html):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).replace("&#x27;", "'").replace("&amp;", "&")
fetched = dt.datetime.now(TZ).isoformat(timespec="seconds")
pl = flat(get("https://www.portfoliolab.app/tools/global-cape-valuations", "portfoliolab_cape.html"))
asof = re.search(r"RESEARCH AFFILIATES, AS OF ([A-Z]+ \d+, \d{4})", pl)
i = pl.find("All 52 markets")
pat = re.compile(r"([A-Z][A-Za-z\.\- ]+?) (DM|EM|Multi) ([\d.]+) ([\d.]+)% (Expensive|Fair|Cheap) ([\d.]+) ([\d.]+) - ([\d.]+) ([\d.]+)")
rows = {}
for m in pat.finditer(pl[i:]):
    name = re.sub(r"^((Expensive|Fair|Cheap) )+", "", m.group(1).strip())
    if name in rows: continue
    rows[name] = dict(market=name, category=m.group(2), cape=float(m.group(3)), percentile=float(m.group(4)), label=m.group(5),
                      hist_median=float(m.group(6)), hist_min=float(m.group(7)), hist_max=float(m.group(8)), expected_real_pct=float(m.group(9)))
sib = flat(get("https://siblisresearch.com/data/cape-ratios-by-country/", "siblis_cape.html"))
sm = re.search(r"against the same period a year earlier\. Market \w+ \d{4} \w+ \d{4} Change (.*?) Price divided", sib)
sib_rows = {}
if sm:
    for m in re.finditer(r"([A-Z][A-Za-z ]+?) ([\d.]+) ([\d.]+) ([+-][\d.]+)", sm.group(1)):
        sib_rows[m.group(1).strip()] = dict(cape_now=float(m.group(2)), cape_year_ago=float(m.group(3)))
with open(os.path.join(D, "regional_cape.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["source", "market", "category", "cape", "percentile_own_history", "hist_median", "hist_min", "hist_max", "fetched_at"])
    for r in rows.values(): w.writerow(["PortfolioLab/ResearchAffiliates", r["market"], r["category"], r["cape"], r["percentile"], r["hist_median"], r["hist_min"], r["hist_max"], fetched])
    for k, r in sib_rows.items(): w.writerow(["Siblis", k, "", r["cape_now"], "", "", "", "", fetched])
out = {"fetched_at": fetched, "portfoliolab_as_of": asof.group(1) if asof else None, "n_markets_portfoliolab": len(rows), "n_markets_siblis": len(sib_rows),
       "portfoliolab": rows, "siblis": sib_rows}
json.dump(out, open(os.path.join(D, "regional_reading.json"), "w"), indent=1)
print(fetched, out["portfoliolab_as_of"], len(rows), len(sib_rows))
for k in ["US Large", "US Small", "Europe", "Europe ex UK", "Japan", "Emerging Markets", "India", "All Country", "Dev ex US Small", "Developed Markets Small", "United Kingdom"]:
    print(k, rows.get(k) or [v for kk, v in rows.items() if kk.startswith(k)][:1])
