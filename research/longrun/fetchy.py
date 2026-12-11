"""Fetch daily adjusted closes from the Yahoo Finance chart API in 4-year chunks (range=max returns coarse data)."""
import json, subprocess, datetime as dt, sys
def fetch(sym, start="1985-01-01", end=None):
    end = end or dt.date.today() + dt.timedelta(days=1)
    s = dt.date.fromisoformat(start); out = {}
    while s < end:
        e = min(dt.date(s.year + 4, 1, 1), end)
        p1 = int(dt.datetime(s.year, s.month, s.day).timestamp()); p2 = int(dt.datetime(e.year, e.month, e.day).timestamp())
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1={p1}&period2={p2}&interval=1d&includeAdjustedClose=true"
        r = subprocess.run(["curl", "-s", "-m", "60", "-A", "Mozilla/5.0", u], capture_output=True, text=True).stdout
        try:
            j = json.loads(r)["chart"]["result"][0]
            ts = j.get("timestamp") or []
            ad = j["indicators"].get("adjclose", [{}])[0].get("adjclose") or j["indicators"]["quote"][0]["close"]
            for t, c in zip(ts, ad):
                if c is not None: out[dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%d")] = c
        except Exception: pass
        s = e
    return out
if __name__ == "__main__":
    for sym in sys.argv[1:]:
        d = fetch(sym); k = sorted(d); print(sym, k[0] if k else None, k[-1] if k else None, len(k))
