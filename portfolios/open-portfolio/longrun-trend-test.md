# Long-run robustness test of the trend-filter decision (research note, not a track record)

*Generated 2026-12-10T12:19:04+03:00 (Europe/Istanbul, UTC+3) by `python engine/cli.py longrun`. Fictional, paper-money, educational portfolio; not investment advice. Hindsight on real past prices; the future will differ.*

**Purpose.** Sebastian asked that the 200-day trend-filter decision not rest on the last 12 months. This test uses the v2.1 engine on multi-decade proxy histories as a **sanity / robustness check (does a rule break in a crash?), not an optimiser**. No parameter was tuned on these results; the four variants were fixed in advance.

## Variants (all use the v2.1 rules: parked contributions, VIX tranche, basket rebalancing, per-region dial simplified, costs 0.10 %)
| | Rule |
|---|---|
| **A** | No trend filter (v2.1) |
| **B** | T1 always buys; **T2, T3 and the VIX fear tranche** execute only when the instrument closes above its **200-day average**; otherwise they wait (cancelled if the tranche unwinds or VIX < 20) |
| **C** | **Every** tranche/fear buy needs close > 200-day average, and satellite money in dial deployments/launch below its 200-day average is redirected to the core funds (the v2.0 rule) |
| **D** | Like B but with the **50-day** average |

## Data sources (all free; Yahoo Finance chart API daily adjusted close = total return where the instrument pays dividends; fetched into the local cache, **not bundled**)
| Sleeve | Proxy used | Yahoo symbol(s) | Fetched (Europe/Istanbul, UTC+3) |
|---|---|---|---|
| CSPX | S&P 500 Total Return index | ^SP500TR | 2026-12-10T12:13 |
| CNDX | Invesco QQQ (Nasdaq-100), adj. close | QQQ | 2026-12-10T12:13 |
| EUNK | 50/50 daily-rebalanced iShares MSCI Germany + United Kingdom ETFs (Europe proxy), adj. close | EWG, EWU | 2026-12-10T12:13, 2026-12-10T12:13 |
| IJPA | iShares MSCI Japan ETF, adj. close | EWJ | 2026-12-10T12:13 |
| EIMI | iShares MSCI Emerging Markets ETF, adj. close | EEM | 2026-12-10T12:13 |
| NDIA | WisdomTree India Earnings ETF, adj. close | EPI | 2026-12-10T12:13 |
| VVSM | PHLX Semiconductor index (price) | ^SOX | 2026-12-10T12:13 |
| GRID | Utilities Select Sector SPDR (power/grid proxy, weak), adj. close | XLU | 2026-12-10T12:13 |
| VPN | Vanguard REIT Index fund (data-centre REIT proxy, weak), adj. close | VGSIX | 2026-12-10T12:13 |
| NUKL | Global X Uranium ETF, adj. close | URA | 2026-12-10T12:13 |
| COPX | Materials Select Sector SPDR (copper/rare-earth miners proxy, weak), adj. close | XLB | 2026-12-10T12:13 |
| HEAL | Health Care Select Sector SPDR, adj. close | XLV | 2026-12-10T12:13 |
| BTCW | Bitcoin spot (Yahoo BTC-USD) | BTC-USD | 2026-12-10T12:13 |
| SGLD | Gold: COMEX front-month futures to 2004-11-18 (continuous, unadjusted roll), then SPDR Gold Shares ETF chained | GC=F, GLD | 2026-12-10T12:13, 2026-12-10T12:13 |
| SMALL | Russell 2000 price index (overflow small-cap proxy) | ^RUT | 2026-12-10T12:13 |
| XEON | 13-week T-bill yield accrual (cash proxy) | ^IRX | 2026-12-10T12:13 |
| BENCH | MSCI ACWI price index (USD, Yahoo STRD) | ^892400-USD-STRD | 2026-12-10T12:13 |

Also: Shiller US CAPE (`ie_data.xls`, shillerdata.com; full history; file fetched 2026-12-10T12:19:04+03:00) for the dial; Cboe `VIX_History.csv` (from 1990; fetched 2026-12-10T11:47:03+03:00). Gold before 2000-08-30 was **not freely fetchable** (LBMA returned 403, Stooq a bot check; I did not work around them), so the dot-com window has no gold sleeve.

## Simplifications and gaps (read before using the numbers)
* USD ETF/index proxies, so no currency effects; ETF adjusted closes include dividends, **^SOX and ^RUT are price indices**, the **benchmark (MSCI ACWI price index) excludes dividends** and therefore understates the benchmark's total return by roughly 2 %/yr – "return vs benchmark" is flattered; compare the variants with each other.
* **One US-CAPE dial for all regions** (no regional CAPE history is freely available); the overflow sleeve is proxied by the Russell 2000 (not small-cap *value*); XEON by accrual of the 13-week T-bill yield.
* Several sleeves are **weak proxies** (utilities for grid, a REIT fund for data centres, materials for copper/rare earths, Germany+UK for Europe). BTC exists only from 2014-09; uranium from 2010-12; India from 2008-03; EM from 2003-04. A sleeve is used in a window only if it has ≥ 372 days of history before the window start; the rest are dropped and the weights renormalised (table below).
* Gold futures series is a continuous unadjusted front-month contract until 2004-11-18, then GLD (chained).
* Windows start fully deployed (launch rule) with SEK-equivalent 1,000,000 and 10,000/month parked contributions; overlapping windows (W7, W8) are not independent. The robustness statistics use only the six non-overlapping windows W1–W6 without BTC.

## Windows and sleeves
| Window | BTC | Period | Sleeves used | Dropped (no data) |
|---|---|---|---|---|
| W1 dot-com crash + recovery | no BTC | 2000-03-27 → 2005-12-30 | CSPX, CNDX, EUNK, IJPA, VVSM, GRID, VPN, COPX, HEAL | EIMI, NUKL, NDIA, BTCW, SGLD |
| W2 GFC crash + recovery | no BTC | 2007-10-01 → 2013-12-31 | CSPX, CNDX, EUNK, IJPA, EIMI, VVSM, GRID, VPN, COPX, HEAL, SGLD | NUKL, NDIA, BTCW |
| W3 calm bull 2013-19 | no BTC | 2013-04-01 → 2019-12-31 | CSPX, CNDX, EUNK, IJPA, EIMI, VVSM, GRID, VPN, NUKL, COPX, HEAL, NDIA, SGLD | BTCW |
| W4 Covid V-crash + boom | with BTC | 2020-01-02 → 2021-12-31 | CSPX, CNDX, EUNK, IJPA, EIMI, VVSM, GRID, VPN, NUKL, COPX, HEAL, NDIA, BTCW, SGLD | – |
| W4 Covid V-crash + boom | no BTC | 2020-01-02 → 2021-12-31 | CSPX, CNDX, EUNK, IJPA, EIMI, VVSM, GRID, VPN, NUKL, COPX, HEAL, NDIA, SGLD | BTCW |
| W5 2022 rate-shock bear | with BTC | 2021-11-01 → 2023-12-29 | CSPX, CNDX, EUNK, IJPA, EIMI, VVSM, GRID, VPN, NUKL, COPX, HEAL, NDIA, BTCW, SGLD | – |
| W5 2022 rate-shock bear | no BTC | 2021-11-01 → 2023-12-29 | CSPX, CNDX, EUNK, IJPA, EIMI, VVSM, GRID, VPN, NUKL, COPX, HEAL, NDIA, SGLD | BTCW |
| W6 AI-boom bull | with BTC | 2023-01-03 → 2026-12-09 | CSPX, CNDX, EUNK, IJPA, EIMI, VVSM, GRID, VPN, NUKL, COPX, HEAL, NDIA, BTCW, SGLD | – |
| W6 AI-boom bull | no BTC | 2023-01-03 → 2026-12-09 | CSPX, CNDX, EUNK, IJPA, EIMI, VVSM, GRID, VPN, NUKL, COPX, HEAL, NDIA, SGLD | BTCW |
| W7 BTC era | with BTC | 2015-10-01 → 2026-12-09 | CSPX, CNDX, EUNK, IJPA, EIMI, VVSM, GRID, VPN, NUKL, COPX, HEAL, NDIA, BTCW, SGLD | – |
| W7 BTC era | no BTC | 2015-10-01 → 2026-12-09 | CSPX, CNDX, EUNK, IJPA, EIMI, VVSM, GRID, VPN, NUKL, COPX, HEAL, NDIA, SGLD | BTCW |
| W8 full 2001-10 on | no BTC | 2001-10-01 → 2026-12-09 | CSPX, CNDX, EUNK, IJPA, VVSM, GRID, VPN, COPX, HEAL, SGLD | EIMI, NUKL, NDIA, BTCW |

## Results (portfolio proxy vs benchmark proxy; CAGR = annualised TWR; trough→recovery = trading days from the max-drawdown trough back to the previous peak)
| Window | BTC | Var | CAGR % | Vol % | Max DD % | Trough→recovery | CAGR − bench (pp) | Bench CAGR % / max DD % |
|---|---|---|---|---|---|---|---|---|
| W1 dot-com crash + recovery | no | A | 0.37 | 13.1 | -32.0 | 735 | 2.45 | -2.09 / -51.5 |
| W1 dot-com crash + recovery | no | B | 0.64 | 13.4 | -33.7 | 699 | 2.73 | -2.09 / -51.5 |
| W1 dot-com crash + recovery | no | C | -0.48 | 14.0 | -38.3 | not yet | 1.60 | -2.09 / -51.5 |
| W1 dot-com crash + recovery | no | D | -0.02 | 13.7 | -35.1 | 794 | 2.07 | -2.09 / -51.5 |
| W2 GFC crash + recovery | no | A | 4.38 | 19.7 | -42.5 | 476 | 4.69 | -0.31 / -59.6 |
| W2 GFC crash + recovery | no | B | 4.40 | 18.5 | -41.1 | 470 | 4.71 | -0.31 / -59.6 |
| W2 GFC crash + recovery | no | C | 4.58 | 18.6 | -41.6 | 470 | 4.89 | -0.31 / -59.6 |
| W2 GFC crash + recovery | no | D | 4.66 | 18.7 | -41.2 | 401 | 4.97 | -0.31 / -59.6 |
| W3 calm bull 2013-19 | no | A | 7.55 | 8.2 | -10.5 | 62 | 0.60 | 6.96 / -20.5 |
| W3 calm bull 2013-19 | no | B | 7.26 | 8.3 | -11.1 | 97 | 0.31 | 6.96 / -20.5 |
| W3 calm bull 2013-19 | no | C | 8.11 | 8.2 | -10.9 | 97 | 1.16 | 6.96 / -20.5 |
| W3 calm bull 2013-19 | no | D | 7.34 | 8.2 | -11.2 | 97 | 0.38 | 6.96 / -20.5 |
| W4 Covid V-crash + boom | yes | A | 25.83 | 18.6 | -23.7 | 53 | 10.76 | 15.07 / -33.9 |
| W4 Covid V-crash + boom | yes | B | 26.48 | 18.3 | -23.0 | 57 | 11.41 | 15.07 / -33.9 |
| W4 Covid V-crash + boom | yes | C | 21.67 | 16.3 | -19.1 | 50 | 6.60 | 15.07 / -33.9 |
| W4 Covid V-crash + boom | yes | D | 27.17 | 17.6 | -22.0 | 55 | 12.10 | 15.07 / -33.9 |
| W4 Covid V-crash + boom | no | A | 15.39 | 16.5 | -21.7 | 52 | 0.32 | 15.07 / -33.9 |
| W4 Covid V-crash + boom | no | B | 16.65 | 16.1 | -20.5 | 52 | 1.58 | 15.07 / -33.9 |
| W4 Covid V-crash + boom | no | C | 16.40 | 15.9 | -19.9 | 52 | 1.33 | 15.07 / -33.9 |
| W4 Covid V-crash + boom | no | D | 16.51 | 15.3 | -19.5 | 50 | 1.44 | 15.07 / -33.9 |
| W5 2022 rate-shock bear | yes | A | 4.59 | 13.6 | -21.0 | 185 | 5.99 | -1.40 / -27.4 |
| W5 2022 rate-shock bear | yes | B | 4.18 | 13.1 | -21.1 | 272 | 5.58 | -1.40 / -27.4 |
| W5 2022 rate-shock bear | yes | C | 3.35 | 12.9 | -21.7 | 276 | 4.75 | -1.40 / -27.4 |
| W5 2022 rate-shock bear | yes | D | 4.14 | 13.6 | -22.0 | 272 | 5.54 | -1.40 / -27.4 |
| W5 2022 rate-shock bear | no | A | 5.73 | 12.0 | -15.3 | 74 | 7.13 | -1.40 / -27.4 |
| W5 2022 rate-shock bear | no | B | 5.08 | 11.6 | -15.3 | 157 | 6.48 | -1.40 / -27.4 |
| W5 2022 rate-shock bear | no | C | 4.35 | 11.5 | -15.9 | 163 | 5.75 | -1.40 / -27.4 |
| W5 2022 rate-shock bear | no | D | 5.01 | 12.1 | -16.2 | 157 | 6.41 | -1.40 / -27.4 |
| W6 AI-boom bull | yes | A | 18.44 | 11.5 | -11.2 | not yet | 2.84 | 15.60 / -16.3 |
| W6 AI-boom bull | yes | B | 17.58 | 11.2 | -11.2 | not yet | 1.98 | 15.60 / -16.3 |
| W6 AI-boom bull | yes | C | 15.33 | 10.2 | -11.8 | not yet | -0.27 | 15.60 / -16.3 |
| W6 AI-boom bull | yes | D | 17.84 | 11.2 | -11.2 | not yet | 2.24 | 15.60 / -16.3 |
| W6 AI-boom bull | no | A | 16.20 | 10.6 | -9.6 | not yet | 0.60 | 15.60 / -16.3 |
| W6 AI-boom bull | no | B | 15.49 | 10.3 | -9.6 | not yet | -0.11 | 15.60 / -16.3 |
| W6 AI-boom bull | no | C | 13.82 | 9.0 | -9.2 | not yet | -1.78 | 15.60 / -16.3 |
| W6 AI-boom bull | no | D | 15.57 | 10.3 | -9.6 | not yet | -0.03 | 15.60 / -16.3 |
| W7 BTC era | yes | A | 16.94 | 13.0 | -23.4 | 52 | 7.33 | 9.61 / -33.9 |
| W7 BTC era | yes | B | 16.70 | 12.9 | -22.9 | 57 | 7.09 | 9.61 / -33.9 |
| W7 BTC era | yes | C | 15.97 | 12.5 | -22.3 | 57 | 6.36 | 9.61 / -33.9 |
| W7 BTC era | yes | D | 16.77 | 12.7 | -22.4 | 270 | 7.16 | 9.61 / -33.9 |
| W7 BTC era | no | A | 11.32 | 11.4 | -21.7 | 52 | 1.71 | 9.61 / -33.9 |
| W7 BTC era | no | B | 11.21 | 11.3 | -20.4 | 50 | 1.60 | 9.61 / -33.9 |
| W7 BTC era | no | C | 10.93 | 10.8 | -19.1 | 50 | 1.32 | 9.61 / -33.9 |
| W7 BTC era | no | D | 11.21 | 11.0 | -19.2 | 50 | 1.60 | 9.61 / -33.9 |
| W8 full 2001-10 on | no | A | 8.80 | 13.8 | -42.3 | 420 | 2.30 | 6.50 / -59.6 |
| W8 full 2001-10 on | no | B | 8.79 | 13.2 | -40.3 | 398 | 2.29 | 6.50 / -59.6 |
| W8 full 2001-10 on | no | C | 8.43 | 13.1 | -41.3 | 406 | 1.93 | 6.50 / -59.6 |
| W8 full 2001-10 on | no | D | 8.79 | 13.4 | -41.1 | 404 | 2.29 | 6.50 / -59.6 |

## Robustness statistics (W1–W6, no BTC; Δ vs A; "regret" = distance to the best variant in that window)
| Variant | Mean Δ CAGR vs A (pp) | Worst Δ CAGR (pp) | Mean Δ max-DD (pp) | Worst Δ max-DD (pp) | Mean Δ vol (pp) | Max regret CAGR (pp) | Max regret max-DD (pp) |
|---|---|---|---|---|---|---|---|
| A | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | 1.26 | 2.20 |
| B | -0.02 | -0.71 | +0.06 | -1.67 | -0.33 | 0.85 | 1.67 |
| C | -0.47 | -2.38 | -0.67 | -6.23 | -0.50 | 2.38 | 6.23 |
| D | -0.09 | -0.72 | -0.19 | -3.07 | -0.31 | 0.77 | 3.07 |

## What the numbers say
* **No variant dominates; A and B are statistically indistinguishable** on average (Δ CAGR ≈ 0, Δ drawdown ≈ 0). B lowers volatility by ~0.3 pp and, over the full 25-year run (W8), shortens the drawdown (−42.3 % → −40.3 %) and the recovery (420 → 398 trading days); in the GFC window max drawdown −42.5 % → −41.1 %.
* **B's cost** is lag: −0.7 to −0.9 pp CAGR in the AI-boom window, −0.7 pp (no BTC) in 2022 where the recovery took 157 days instead of 74, and a slightly *worse* dot-com drawdown (−33.7 % vs −32.0 %).
* **C (the old v2.0 rule) is the least robust**: worst regret in both CAGR (up to −2.4 pp) and drawdown (dot-com −38.3 % vs −32.0 %; it had not recovered by the end of that window), worst in the AI boom, 2022 and the BTC windows; its only wins are the calm 2013–19 bull and the volatility of 2020.
* **D** behaves like B but with a larger worst-case drawdown regret (−3.1 pp, dot-com).
* **Monthly-deployment sensitivity** (old contribution rule instead of parked contributions): the same ranking (A mean 0, B −0.12 pp, C −0.62 pp, D −0.18 pp CAGR; worst Δ drawdown B −2.4 pp, C −4.1 pp).

## Why the filter matters little here, and what it can and cannot do
T2/T3 are only 20 % and 25 % of an instrument's target (fear tranche ≤ 30 % of equity targets), so any filter on them can move the result only by a bounded amount; the big protections are elsewhere (the dial, the 20 % reserve, caps, trims). A trend filter on **T1** or on **deployments** (C) delays the first purchase and is where the damage in strong, fast markets comes from.

## Scenarios (forward-looking reasoning; the backtest windows are analogues, not forecasts – see `strategy.md`, "Why we don't just trust the backtest")
| Scenario | Backtest analogue | A (none) | B (T2/T3/fear need 200d) | C (all buys) | Reasoning |
|---|---|---|---|---|---|
| AI boom continues / accelerates | W6 2023–26 | best | −0.7 to −0.9 pp | −2.4 to −3.1 pp | Few tranches fire in a steady uptrend; B costs little, C throttles satellite deployment and lags |
| AI bubble bursts (sector −50 % … −80 %) | W1 dot-com, W2 GFC | DD −32 % / −42.5 % | DD −33.7 % / −41.1 % | DD −38.3 % / −41.6 % | Mixed: waiting avoids part of the knife-catching in a long bear but not consistently; protection comes from caps, trims and the reserve |
| Stagflation / high rates | W5 2022 | best | −0.7 pp, slower recovery | −1.4 pp | A moving-average gate lags whipsaw/range markets |
| Fast V-shaped crash | W4 2020 | good | +0.6 to +1.3 pp | mixed | T1 buys at once; deeper tranches wait for the recapture, which came quickly. A faster V would make B's waiting costlier |
| Slow grinding bear | W1 2000–02, W2 | baseline | slightly lower vol, modest DD help | worst | Averaging down early (A) vs waiting (B): small difference, C hurts |
| New sector leadership / regime change | none (can't be tested) | no assumption about leaders | lag at rotations, bounded to T2/T3 | lag on every new position | Fewer rules that rely on past price behaviour = less exposure to a regime that has not happened yet |

## Recommendation – adopted as v2.2 (2026-12-10)
**Variant B** has a small worst-case regret on CAGR (≈ 0.85 pp; D 0.77, A 1.26, C 2.38) and the smallest on drawdown (1.7 pp; A 2.2, D 3.1, C 6.2), lower volatility than A, the better long-run drawdown/recovery, and it never delays the **first** tranche or any deployment. The evidence for B over A is **weak** (the two are close); the evidence **against C** is clear. **Adopted:** Sebastian delegated the choice ("change in the best way, not based on just this year"); variant B is the official rule from v2.2 (pre-launch, 2026-12-10; `trend_filter.enabled: true`).
