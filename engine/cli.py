#!/usr/bin/env python3
"""Open Portfolio engine CLI.  All strategy parameters come from portfolios/<name>/portfolio.config.yaml.

  python engine/cli.py fetch-prices     download daily closes (Yahoo), FX and VIX into the data cache
  python engine/cli.py triggers         1-year volatility, vol-scaled drop triggers, drawdown from 52-week high, crossed tranches
  python engine/cli.py dial             per-region valuation readings -> invested share, XEON / overflow targets
  python engine/cli.py dayone           launch-day allocation in base currency (launch capital, already-crossed tranches)
  python engine/cli.py snapshot         current state of the live ledger: holdings, weights, TWR, XIRR vs benchmark
  python engine/cli.py returns          TWR / XIRR from ledger/snapshots.csv + ledger/cash_flows.csv
  python engine/cli.py hindsight        12-month HINDSIGHT comparison (a) previous version, (b) v2.1, (c) benchmark - NOT a track record
  python engine/cli.py crash-playbook   regenerate crash-playbook.md
  python engine/cli.py longrun          multi-decade robustness test of the trend-filter variants (proxy histories fetched into the cache) -> longrun-trend-test.md
  python engine/cli.py adjust --set k=v  WHAT-IF hindsight + day-one for visitor slider values (bounds in config "adjustable"; never touches ledger)
  python engine/cli.py backtest         Crash Lab: historical crash backtests -> site/public/data/crash_lab.json (use --fetch to refresh prices)
  python engine/cli.py indicators       Economic indicators dashboard -> site/public/data/indicators.json (use with live fetch; CI uses pinned file)

Options: --portfolio NAME|PATH (default open-portfolio).  Market data cache: $OP_DATA_DIR or ~/.cache/open-portfolio/<name> (not committed).
"""
import argparse, csv, json, os, subprocess, sys, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from config import load_portfolio

def run_script(name, cfg, extra=()):
    env = dict(os.environ, OP_DATA_DIR=cfg["_data"], OP_PORTFOLIO=cfg["_dir"])
    r = subprocess.run([sys.executable, os.path.join(HERE, name), *extra], env=env)
    if r.returncode: sys.exit(r.returncode)

def fetch_vix(cfg):
    url = cfg["fear_tranche"]["source"]; out = os.path.join(cfg["_data"], "fear"); os.makedirs(out, exist_ok=True)
    subprocess.run(["curl", "-sL", "-m", "90", "-A", "Mozilla/5.0", url, "-o", os.path.join(out, "VIX_History.csv")], check=True)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["fetch-prices", "triggers", "dial", "dayone", "snapshot", "returns", "hindsight", "crash-playbook", "adjust", "longrun", "backtest", "indicators"])
    ap.add_argument("--portfolio", default="open-portfolio")
    ap.add_argument("--write-ledger", action="store_true", help="dayone: append launch rows to ledger/ (real prices required)")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="adjust: adjustable parameter and value (repeatable)")
    a = ap.parse_args(); cfg = load_portfolio(a.portfolio)
    if a.command == "fetch-prices":
        run_script("fetch_vol.py", cfg); run_script("fetch_cape.py", cfg); run_script("fetch_regional_valuation.py", cfg); fetch_vix(cfg)
        print("data cache:", cfg["_data"])
    elif a.command == "triggers":
        run_script("fetch_vol.py", cfg); show_triggers(cfg)
    elif a.command == "dial":
        run_script("fetch_cape.py", cfg); run_script("fetch_regional_valuation.py", cfg); show_dial(cfg)
    elif a.command == "dayone":
        import liveday
        if a.write_ledger:
            import ledger_io
            s = ledger_io.run_dayone_write(cfg)
            print(json.dumps({k: s[k] for k in ("snapshot_date", "skipped_instruments", "n_trades")}, indent=2))
            r = s["result"]
            print(f"NAV ~{sum(v['sek'] for v in r['final_weights'].values()):,.0f} SEK; risk share {100*r.get('risk_asset_share_end',0):.1f}%")
        else:
            liveday.dayone(cfg)
    elif a.command == "snapshot":
        import liveday; liveday.snapshot(cfg)
    elif a.command == "returns":
        import liveday; liveday.returns(cfg)
    elif a.command == "longrun":
        run_script("longrun.py", cfg); run_script("longrun_report.py", cfg)
    elif a.command == "adjust":
        import adjust; vals = dict(x.split("=", 1) for x in a.set)
        out = adjust.whatif(cfg, vals); p = os.path.join(cfg["_data"], "adjust_whatif.json")
        json.dump(out, open(p, "w"), indent=1, default=str); print(json.dumps(out, indent=1, default=str)[:3000])
    elif a.command == "hindsight":
        run_script("run_hindsight.py", cfg)
    elif a.command == "crash-playbook":
        run_script("crash_playbook.py", cfg)
    elif a.command == "indicators":
        import indicators as ind
        p = os.path.join(HERE, "..", "site", "public", "data", "indicators.json")
        if os.environ.get("OP_SKIP_FETCH") == "1" and "--fetch" not in sys.argv:
            if os.path.exists(p):
                data = json.load(open(p))
                data = ind.merge_content(data, cfg["_dir"])
                json.dump(data, open(p, "w"), indent=1)
                print("OP_SKIP_FETCH=1: refreshed copy on committed", p)
                sys.exit(0)
        ind.write_site_json(fetch=True, portfolio_dir=cfg["_dir"])
    elif a.command == "backtest":
        import crash_lab_build
        extra = []
        if "--fetch" in sys.argv:
            extra.append("--fetch")
        if "--grid" in sys.argv:
            extra.append("--grid")
        r = subprocess.run([sys.executable, os.path.join(HERE, "crash_lab_build.py"), "--portfolio", a.portfolio, *extra], env=dict(os.environ, OP_DATA_DIR=cfg["_data"], OP_PORTFOLIO=cfg["_dir"]))
        if r.returncode:
            sys.exit(r.returncode)

def show_triggers(cfg):
    v = json.load(open(os.path.join(cfg["_data"], "volatility.json")))["instruments"]
    print(f"fetched {v and json.load(open(os.path.join(cfg['_data'], 'volatility.json')))['fetched_at']}")
    print(f"{'id':6}{'vol 1y':>8}{'trigger':>9}{'drawdown':>10}  crossed tranches")
    for k, r in v.items():
        if "trigger" not in r: continue
        dd = -r["drawdown_from_52w_high"]; n = sum(1 for m in (1, 1.5, 2) if dd >= m * r["trigger"])
        print(f"{k:6}{r['vol_1y']*100:7.1f}%{r['trigger']*100:8.1f}%{dd*100:9.1f}%  {n if k not in ('XEON','BENCH') else '-'}")

def show_dial(cfg):
    import engine as E
    env_ids = [u["id"] for u in cfg["universe"]] + ["BENCH", "XEON"]
    # reading only; use engine's dial maths on the last common close
    import datetime
    env = E.Env(env_ids); last = max(env.P["BENCH"])
    us, m = env.us_pct(last); gp = E.V3["grp_pct"](us)
    bands = cfg["dial"]["bands"]
    def d_of(p):
        for b in bands:
            if p < b["below"]: return b["dial"]
    print(f"last close {last}; US CAPE month used {m}")
    for g, p in gp.items(): print(f"  {g:5} percentile {p:5.1f} -> dial {d_of(p)*100:.0f}%")
if __name__ == "__main__":
    main()
