# Ledger schema

All ledgers are **append-only plain-text files in the public git repository**. A row is never edited or deleted. A mistake is fixed by appending a *correction row* that references the original (`corrects_id`). Git history is the audit trail. Timestamps are ISO 8601 with offset, in Europe/Stockholm (e.g. `2026-12-11T17:35:00+01:00`).

Example (empty, header-only) files are in `ledger/`.

## 1. `ledger/trades.csv`

One row per paper trade.

| Column | Type | Description |
|---|---|---|
| `trade_id` | string | `T-YYYYMMDD-NNN`, unique, never reused |
| `timestamp` | ISO 8601 | Fill time = close of the execution day (rulebook §4, §11) |
| `signal_timestamp` | ISO 8601 | When the rule fired (close of the previous trading day) |
| `instrument_id` | string | ID from `universe.csv` (e.g. `VVSM`) |
| `isin` | string | ISIN |
| `ticker` | string | Ticker on the listing used |
| `exchange` | string | Exchange MIC or name |
| `side` | `BUY` / `SELL` | Long only; no shorts |
| `quantity` | decimal | Units (fractional allowed) |
| `price` | decimal | Fill price in listing currency |
| `currency` | string | Listing currency (EUR, USD) |
| `fx_rate_to_base` | decimal | Units of base currency per 1 unit of listing currency (1 if same) |
| `fx_source` | string | e.g. `Yahoo EURSEK=X close` |
| `fx_fetch_time` | ISO 8601 | When the FX rate was fetched |
| `gross_value_base` | decimal | quantity × price × fx |
| `cost_base` | decimal | Notional cost, 0.10 % of gross (rulebook §11) |
| `price_source` | string | e.g. `Yahoo Finance chart API EUNL.DE` |
| `price_fetch_time` | ISO 8601 | When the price was fetched |
| `rule_id` | string | Rule that caused the trade (list below) |
| `thesis_link` | string | Relative link, e.g. `theses/ai-infrastructure.md` (or `core` / `reserve`) |
| `drawdown_at_signal` | decimal | Drawdown from the 52-week high at the signal (if relevant) |
| `trigger_used` | decimal | Trigger value in force (e.g. 0.30) |
| `note` | string | Plain-language reason, one or two sentences |
| `corrects_id` | string | Empty, or the `trade_id` this row corrects |

**Rule IDs:** `R-LAUNCH` (initial purchase), `R-DROP-T1`, `R-DROP-T2`, `R-DROP-T3` (§4), `R-LAUNCH-DCA` (§5), `R-RESERVE-CEIL` (§6), `R-REBAL-TRIM` (§8a), `R-AI-TRIM` (§8d), `R-REBAL-CAL` / `R-REBAL-BAND` (§7 basket rebalance), `R-REBAL-RESERVE` (v2.1: laggard topped up from parked reserve), `R-FEAR-F1`, `R-FEAR-F2`, `R-FEAR-F3`, `R-FEAR-UNWIND` (§4a), `R-OVERFLOW` (§6), `R-DIAL` (§5.4 deployment), `R-UNWIND` (§8b), `R-CAP` (§3/§8c), `R-THESIS-EXIT` (§9), `R-CHANGELOG-<id>` (trade caused by a changelog decision).

## 2. `ledger/snapshots.csv`

One row per instrument per snapshot (long format), plus one `TOTAL` row and one `BENCHMARK` row per snapshot. Daily snapshots after the Xetra close; the Friday snapshot is flagged `weekly=true` and is the one shown on the site's performance chart.

| Column | Description |
|---|---|
| `snapshot_id` | `S-YYYYMMDD` |
| `snapshot_date` | Date of the close used |
| `generated_at` | ISO 8601 time the snapshot was produced |
| `weekly` | `true` if Friday snapshot |
| `row_type` | `POSITION`, `RESERVE`, `TOTAL`, `BENCHMARK` |
| `instrument_id`, `isin` | For POSITION/RESERVE (benchmark row uses `ACWI` / `IE00B6R52259`) |
| `units` | Units held (end of day) |
| `price`, `currency` | Close in listing currency |
| `fx_rate_to_base`, `fx_source`, `fx_fetch_time` | FX used for valuation |
| `value_base` | Value in base currency |
| `weight_pct` | Share of total NAV |
| `target_weight_pct`, `cap_pct` | From universe at that date |
| `drawdown_from_52w_high` | Current drawdown |
| `price_source`, `price_fetch_time` | Source of the close and when fetched |
| `stale_prices` | `true` if the close is from an earlier date (market closed) |
| `cumulative_return_pct` | TOTAL/BENCHMARK rows: since launch, in base currency, after costs |
| `benchmark_value_base` | On the TOTAL row: benchmark value on the same date |
| `excess_return_pp` | On the TOTAL row: portfolio minus benchmark cumulative return (percentage points) |
| `corrects_id` | Empty or the `snapshot_id` this row corrects |
| `external_cash_flow_base` | TOTAL and BENCHMARK rows: contribution received on this date (0 if none), from `cash_flows.csv` |
| `cumulative_contributions_base` | TOTAL and BENCHMARK rows: starting capital + all contributions to date |
| `subperiod_return` | TOTAL and BENCHMARK rows: V_t ÷ (V_(t−1) + CF_t) − 1 (end-of-day convention) |
| `twr_cumulative_pct` | TOTAL and BENCHMARK rows: chained time-weighted return since launch |
| `xirr_pct` | TOTAL and BENCHMARK rows: annualised money-weighted return since launch (starting capital and contributions negative, current value positive) |
| `invested_share_pct` | TOTAL row: 1 − reserve weight |
| `dial_target_invested_pct` | TOTAL row: dial target in force (rulebook §5) |
| `dial_cape_percentile` | TOTAL row: trailing-30-year CAPE percentile used (with `dial_cape_month`) |
| `dial_cape_month` | TOTAL row: CAPE month used (latest completed month, lag rule) |

Rules: the benchmark row uses the same date, the same FX timestamp and the same costs as the portfolio (see `benchmark.md`). Weights in the POSITION + RESERVE rows must sum to 100 % ± 0.01.

## 2a. `ledger/cash_flows.csv` (new)

External money added to (or, if ever, removed from) the portfolio. Append-only. **Each contribution produces two rows** – one for the portfolio and one for the benchmark – with the same date and amount, so the comparison stays like for like.

| Column | Description |
|---|---|
| `cash_flow_id` | `CF-YYYYMMDD-P` (portfolio) / `CF-YYYYMMDD-B` (benchmark) |
| `date` | Contribution date = first trading day of the month (Xetra calendar) |
| `timestamp` | ISO 8601 time of the close used (Europe/Stockholm) |
| `applies_to` | `PORTFOLIO` or `BENCHMARK` |
| `type` | `initial_capital`, `deposit` (monthly contribution), `withdrawal` (not planned) |
| `amount` | Amount, positive for deposits |
| `currency` | Base currency (SEK) |
| `amount_base` | Same in base currency (equal to `amount` when currency = base) |
| `fx_rate_to_base`, `fx_source` | Only if the contribution were in another currency |
| `rule_id` | `R-CONTRIB-MONTHLY` (parked in XEON, v2.1), `R-LAUNCH` |
| `changelog_ref` | Empty, or the changelog entry that changed the contribution amount |
| `note` | Plain-language note |
| `corrects_id` | Empty or the id this row corrects |

Example rows (illustrative, not executed):
```
CF-20270104-P,2027-01-04,2027-01-04T17:35:00+01:00,PORTFOLIO,deposit,10000,SEK,10000,,,R-CONTRIB-MONTHLY,,Monthly contribution,
CF-20270104-B,2027-01-04,2027-01-04T17:35:00+01:00,BENCHMARK,deposit,10000,SEK,10000,,,R-CONTRIB-MONTHLY,,Monthly contribution (benchmark, identical),
```

## 3. `ledger/changelog.md`

Reverse-chronological is *not* allowed – **new entries are appended at the end**. Every entry uses this block:

```
## [2026-12-11] v1.1 – <short title>
- **Type:** rule change | instrument change | correction | data-source change | thesis decision
- **What changed:** exact text/numbers before → after, with section numbers
- **Why:** reason in plain language (and evidence/link)
- **Proposed by:** AI agent / Sebastian Gedda
- **Approved by:** Sebastian Gedda (date)
- **Effective:** date (next trading day or later; never retroactive)
- **Affects past results?** No (history is not restated)
- **Commit:** <git hash of the change>
```

## 4. `ledger/rule-snapshots/` (recommended)
At every quarterly refresh, the computed volatilities, triggers and trigger prices are saved as `rule-snapshots/YYYY-QN.json` (output of `engine/fetch_vol.py`) so any past trade can be checked against the exact trigger values then in force.

## 5. Integrity
* Commits to `ledger/` are signed or at least made only by the automation account; the site shows the latest commit hash on each page.
* A weekly script checks that each trade has a `rule_id` that exists, that weights sum to 100 %, that the powder (XEON + overflow) never goes below zero and that XEON stays at or below its 20 % cap unless nothing is eligible for overflow, and that no row is edited (git diff shows additions only).
