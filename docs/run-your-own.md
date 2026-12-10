# Run your own portfolio (template guide)

This repository is a **template**: the engine (`engine/`) is generic; a portfolio is a folder `portfolios/<name>/` with its own config, ledger, theses and changelog. `portfolios/open-portfolio/` is the reference instance.

## 1. Create your instance
```bash
cp -r portfolios/open-portfolio portfolios/my-portfolio
rm portfolios/my-portfolio/ledger/*.csv        # keep the header rows only (they are headers already)
```
Edit `portfolios/my-portfolio/portfolio.config.yaml`:
* `portfolio`: name, base currency, launch capital, timezone.
* `universe`: instruments (id, ISIN, Yahoo symbol, listing currency, strategy weight, cap, role core/satellite/overflow, valuation group). Strategy weights of core + satellites must sum to 100.
* `reserve`, `benchmark`, `fx`, `costs`, `contributions` (amount, parked-in-reserve rule).
* `drop_buying` (base drop, floor, cap, tranche levels/sizes), `fear_tranche` (VIX levels), `dial` (bands, boosts, valuation groups and sources), `overflow`, `profit_taking`, `rebalancing`.
Rewrite `rulebook.md` and `theses/` for your rules; keep the disclaimer (`compliance.md`) accurate for your situation.

## 2. Install
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt      # pyyaml, xlrd
```

## 3. Run
```bash
python engine/cli.py fetch-prices   --portfolio my-portfolio   # prices, FX, CAPE, VIX -> local cache
python engine/cli.py triggers       --portfolio my-portfolio
python engine/cli.py dial           --portfolio my-portfolio
python engine/cli.py dayone         --portfolio my-portfolio
python engine/cli.py snapshot       --portfolio my-portfolio   # writes ledger/snapshots.csv once trades exist
python engine/cli.py returns        --portfolio my-portfolio   # TWR and XIRR from the ledger
python engine/cli.py hindsight      --portfolio my-portfolio   # 12-month hindsight, NOT a track record
python engine/cli.py crash-playbook --portfolio my-portfolio
```
The data cache is `$OP_DATA_DIR` (default `~/.cache/open-portfolio/<name>`) and is **not** committed.

## 4. Paper-trading discipline
* Ledgers are append-only; corrections are new rows. Rule changes need a dated changelog entry.
* Record the price source and fetch time on every trade.
* Everything is fictional/educational unless you decide otherwise; check the legal notes in `compliance.md` before publishing.
