# Benchmark – Open Portfolio

*Draft v1 – fictional (paper-money) educational portfolio. Not investment advice.*

## Chosen benchmark instrument

| Field | Value |
|---|---|
| Name | iShares MSCI ACWI UCITS ETF USD (Acc) |
| ISIN | **IE00B6R52259** |
| Ticker / listing used | **IUSQ**, Xetra (Deutsche Börse), **EUR** |
| Other listings (same ISIN) | London (ISAC, USD), Euronext Amsterdam (SSAC, EUR), Borsa Italiana (ISAC, EUR), SIX (SSAC, USD) |
| Index | MSCI All Country World (ACWI) |
| TER | 0.20 % p.a. |
| Replication / policy | Physical (optimised sampling), accumulating (dividends reinvested), fund currency USD, unhedged |
| Fund size | EUR 32.1 bn (justETF, fetched 2026-12-10) |
| Launch | 21 October 2011 |
| Data source for prices | Yahoo Finance chart API, symbol `IUSQ.DE` |

Master data source: justETF fund profile, fetched 2026-12-10 around 08:40 (Europe/Stockholm) with `engine/justetf_lookup.py`.

## Why this ETF

* **It is the investable version of the target index.** The goal is "beat MSCI ACWI", and this fund tracks exactly that index.
* **Liquid and large.** EUR 32 bn in assets, listed on many European venues.
* **Accumulating = total return.** Dividends are reinvested inside the fund, so the price series *is* a total-return series (net of the 0.20 % TER and withholding-tax leakage of the fund). No dividend bookkeeping is needed, which keeps the public numbers easy to audit.
* **Same venue and currency as most of the portfolio.** 10 of 11 holdings are Xetra/EUR listings, so benchmark and portfolio prices are sampled the same way (same exchange hours, same close).
* **UCITS, Irish-domiciled**, available to Swedish retail investors with a KID.

**Alternative considered:** State Street SPDR MSCI ACWI UCITS ETF (IE00B44Z5B48, ticker SPYY, TER 0.12 %, EUR 19.6 bn). Cheaper, also fine. If we ever switch, it is a dated changelog entry and the old series stays in the history (see rulebook §13). iShares was chosen because of size (higher liquidity) and a slightly longer, deeper trading history.

**Honest limitation:** the ETF is a proxy for the index. It lags the raw MSCI ACWI net total return index by roughly its TER plus small tracking error. That is a *fair* handicap for the benchmark – the portfolio also pays TERs, and nobody can buy the raw index for free.

## How benchmark returns are computed

1. **Start value.** On launch day (L), the benchmark "buys" the same starting capital (in the base currency, see `proposal.md`) at the **same fill price rule** as the portfolio: the Xetra closing price of the fill day, converted at the same FX rate and timestamp. The benchmark also pays the same notional trading cost (0.10 %, see rulebook §11) on that single purchase, so the comparison is like for like. After that it never trades.
2. **Same dates as snapshots.** For every portfolio snapshot (daily close and the weekly Friday snapshot) the benchmark is valued at the Xetra close **of the same date**. If Xetra is closed that day, both portfolio and benchmark use the last available close and the snapshot is flagged `stale_prices=true`.
2b. **Monthly contributions (new 2026-12-10).** The benchmark receives the **same contribution (SEK 10,000) on the same date** (first trading day of the month) as the portfolio, invested in full in the benchmark ETF at that day's close, with the same notional 0.10 % cost. Both series are logged in `ledger/cash_flows.csv`. Returns are reported as **TWR** (strategy, contribution-neutral) and **XIRR** (investor experience); see rulebook §1.
3. **Total return.** Because the fund accumulates, benchmark value = units × close. No dividend adjustment is needed. The units never change.
4. **FX handling.** The base currency is the one chosen in `proposal.md` (recommended: SEK). The benchmark is converted **from EUR to the base currency at the same FX rate and the same timestamp** as the portfolio's EUR positions. Consequence: for the 10 EUR-listed holdings and the benchmark, FX moves cancel exactly in the *relative* comparison, and what remains is the real difference in what we own. Bitcoin (USD listing) is converted USD→base at its own rate; the effect is part of the portfolio's genuine risk and is not hidden.
5. **FX source.** Yahoo Finance daily FX (`EURSEK=X`, `USDSEK=X`, `EURUSD=X`) sampled at the portfolio price timestamp; stored in every snapshot row as `fx_rate_source`. These are indicative market rates, not official reference rates. A future upgrade could be the ECB/Riksbank daily reference rates (changelog entry).
6. **Headline metrics shown publicly.** Cumulative return, annualised return (CAGR), excess return (percentage points) and *return multiple* (portfolio cumulative return ÷ benchmark cumulative return, only shown while the benchmark return is positive), max drawdown of both, and 1-year rolling volatility of both. Since-launch only; no cherry-picked windows.
7. **No restatement.** If the benchmark ETF has a corporate action (split/consolidation), the adjustment is documented in the changelog and applied transparently with the raw series kept. (Real example found while building this project: Yahoo's Paris/Amsterdam price series for the Bitcoin ETP contained an unadjusted jump – see `volatility.md`, data-quality notes. The same checks run on the benchmark series.)

## Data-quality checks run on every fetch
* Largest daily move > 25 % flagged for manual review (possible unadjusted split).
* Runs of identical closing prices (stale) counted and reported.
* Missing dates reported; the last available close is used and flagged.
