#!/usr/bin/env python3
"""Fetch Shiller's US stock-market data (ie_data.xls, from https://shillerdata.com/) and compute the CAPE-based valuation percentile
used by the 'invested-share dial' (rulebook §5).
Monthly file; the latest row can be a partial month (see the file's own note) -> we use the latest COMPLETED month and report both.
Needs: xlrd (.venv). Output: data/valuation/cape_monthly.csv, data/valuation/dial_reading.json"""
import xlrd, csv, json, os, datetime as dt, subprocess
from zoneinfo import ZoneInfo
TZ = ZoneInfo("Europe/Stockholm")
URL = "https://img1.wsimg.com/blobby/go/e5e77e0b-59d1-44d9-ab25-4763ac982e53/downloads/0d0587e6-7cac-4f90-aca1-314aab25f4ae/ie_data.xls"
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(os.environ.get("OP_DATA_DIR", os.path.expanduser("~/.cache/open-portfolio/open-portfolio")), "valuation"); os.makedirs(D, exist_ok=True)
XLS = os.path.join(D, "shiller_ie_data.xls")
subprocess.run(["curl", "-sL", "-m", "90", "-A", "Mozilla/5.0", URL, "-o", XLS], check=True)
fetched = dt.datetime.now(TZ).isoformat(timespec="seconds")
WINDOW_MONTHS = 360   # trailing 30 years
# Dial mapping (rulebook §5): valuation percentile band -> base invested share
BANDS = [(0, 20, 0.95), (20, 40, 0.85), (40, 60, 0.70), (60, 80, 0.60), (80, 101, 0.50)]
DD_BOOST = [(0.30, 0.15), (0.20, 0.10), (0.10, 0.05)]   # benchmark drawdown from 52w high >= x -> +boost (checked high to low)
MIN_INV, MAX_INV = 0.50, 0.95

def load():
    b = xlrd.open_workbook(XLS); s = b.sheet_by_name("Data"); rows = []
    for r in range(8, s.nrows):
        d = s.cell_value(r, 0); cape = s.cell_value(r, 12)
        if not isinstance(d, float): continue
        yr = int(d); mo = round((d - yr) * 100)
        rows.append({"month": f"{yr}-{mo:02d}", "k": yr * 12 + mo - 1, "cape": cape if isinstance(cape, float) else None,
                     "sp500_price": s.cell_value(r, 1) if isinstance(s.cell_value(r, 1), float) else None})
    return rows

def pct_rank(vals, x):   # share of window values <= x, in %
    return 100.0 * sum(1 for v in vals if v <= x) / len(vals)

def dial_base(p):
    for lo, hi, inv in BANDS:
        if lo <= p < hi: return inv
    return 0.50

def dd_boost(dd):
    for th, b in DD_BOOST:
        if dd >= th: return b
    return 0.0

def percentile_series(rows):
    """rolling trailing-30y percentile of CAPE for each month (uses only data up to that month)"""
    out = {}
    valid = [r for r in rows if r["cape"] is not None]
    for r in valid:
        w = [q["cape"] for q in valid if r["k"] - WINDOW_MONTHS < q["k"] <= r["k"]]
        if len(w) == WINDOW_MONTHS: out[r["month"]] = pct_rank(w, r["cape"])
    return out

if __name__ == "__main__":
    rows = load(); ps = percentile_series(rows)
    with open(os.path.join(D, "cape_monthly.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["month", "cape", "trailing_30y_percentile_pct"])
        for r in rows:
            if r["cape"] is not None: w.writerow([r["month"], round(r["cape"], 4), round(ps[r["month"]], 2) if r["month"] in ps else ""])
    valid = [r for r in rows if r["cape"] is not None]
    today = dt.datetime.now(TZ).date()
    completed = [r for r in valid if r["month"] < today.strftime("%Y-%m")]
    last_c, last_all = completed[-1], valid[-1]
    out = {"source": "Shiller, 'US Stock Price, Earnings and Dividends as well as Interest Rates and CAPE since 1871' (shillerdata.com), ie_data.xls",
           "url": URL, "fetched_at": fetched, "file_last_saved_in_excel": None,
           "latest_row_month": last_all["month"], "latest_row_cape": last_all["cape"],
           "latest_completed_month": last_c["month"], "cape_completed_month": last_c["cape"],
           "percentile_30y_completed_month": ps[last_c["month"]], "percentile_30y_latest_row": ps.get(last_all["month"]),
           "window_months": WINDOW_MONTHS}
    json.dump(out, open(os.path.join(D, "dial_reading.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))
