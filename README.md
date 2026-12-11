# Open Portfolio – reusable template for a rule-based, AI-run paper portfolio

*Launch-ready draft, rulebook v2.2 (pre-launch), 2026-12-10. Fictional, paper-money, educational portfolio; not investment advice. Nothing has been traded, created in GitHub or published.*

The engine is generic. **Every strategy parameter lives in one config file**, and a portfolio is a folder `portfolios/<name>/`. The reference instance is `portfolios/open-portfolio/`.

## Layout
```
engine/                      small CLI + engine (reads only the portfolio config and the data cache)
  cli.py                     fetch-prices | triggers | dial | dayone | snapshot | returns | hindsight | crash-playbook
  engine.py                  unified simulation engine (launch allocation, hindsight)
  config.py                  loads portfolios/<name>/portfolio.config.yaml; data cache = $OP_DATA_DIR or ~/.cache/open-portfolio/<name>
  fetch_vol.py, fetch_cape.py, fetch_regional_valuation.py   fetch scripts for third-party data (not bundled)
  liveday.py                 dayone / snapshot / returns (TWR, XIRR) from the ledger
  run_hindsight.py, ablation.py, correlation.py, crash_playbook.py, make_volatility_md.py, adjust.py (site what-if)
  longrun.py, fetch_longrun.py, longrun_report.py   multi-decade robustness test of the trend-filter variants (proxy histories fetched into the cache, not bundled)
portfolios/open-portfolio/   the reference instance
  portfolio.config.yaml      ALL strategy parameters: universe, weights, caps, triggers, dial bands/sources, fear tranche, overflow, rebalancing, contributions, base currency, benchmark
  rulebook.md (v2.2), strategy.md, proposal.md, valuation.md, volatility.md, crash-playbook.md, compliance.md, benchmark.md, ledger-schema.md
  universe.csv, theses/, ledger/ (trades, snapshots, cash flows, changelog – headers only), data/ (derived, cited outputs only), designs/v1-previous.yaml (old design, hindsight only)
docs/run-your-own.md         "Run your own portfolio" guide
docs/site-spec.md            site "Adjust" panel spec (bounded what-if sliders, client-side only)
docs/automation.md           planned GitHub Actions (daily trigger check, weekly snapshot) – not enabled
research/legacy-scripts/     superseded scripts, kept for the record
```

## Quick start
```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python engine/cli.py fetch-prices    # Yahoo prices + FX, Shiller CAPE, regional CAPE, Cboe VIX -> local cache
python engine/cli.py triggers
python engine/cli.py dial
python engine/cli.py dayone
python engine/cli.py hindsight
python engine/cli.py crash-playbook
python engine/cli.py longrun       # multi-decade trend-filter robustness test -> portfolios/<name>/longrun-trend-test.md
```
Add `--portfolio <name>` to use another instance.

## v2.1 rules (Sebastian, 2026-12-10)
1. The 200-day trend filter was removed entirely in v2.1 (see v2.2 below).
2. The monthly SEK 10,000 contribution always goes into the reserve (XEON) first and is deployed only when a buy signal fires: drop tranche, regional dial rising, VIX fear tranche, rebalancing.
3. Launch day is fully deployed (the previous "waived" column): ≈ 80 % risk assets.

## v2.2 (2026-12-10, pre-launch)
Sebastian delegated the trend-filter choice ("change in the best way, not based on just this year"). **Variant B is official:** T1 always buys; T2/T3 and the VIX fear tranche need the instrument's price above its 200-day average, otherwise they wait; monthly contributions park in XEON until a buy signal (`trend_filter.enabled: true`, `variant: B` in the config). Basis: multi-decade robustness test plus scenario reasoning (`portfolios/open-portfolio/longrun-trend-test.md`).

## Data and licensing
* Third-party raw data (Yahoo prices/FX, Shiller CAPE, Research Affiliates CAPE via Portfolio Lab, Siblis, Cboe VIX) is **not bundled**; the fetch scripts download it into a local cache. The ledger stores only traded prices, with source and fetch time.
* Suggested licences (not yet decided): **MIT** for code (`LICENSE-CODE`), **CC BY 4.0** for content (`LICENSE-CONTENT.md`).
