# Long-run robustness test of the trend-filter decision (research note, not a track record)

*Generated {{GENERATED}} (Europe/Istanbul, UTC+3) by `python engine/cli.py longrun`. Fictional, paper-money, educational portfolio; not investment advice. Hindsight on real past prices; the future will differ.*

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
{{SOURCES}}

Also: Shiller US CAPE (`ie_data.xls`, shillerdata.com; full history; file fetched {{SHILLER}}) for the dial; Cboe `VIX_History.csv` (from 1990; fetched {{VIX}}). Gold before 2000-08-30 was **not freely fetchable** (LBMA returned 403, Stooq a bot check; I did not work around them), so the dot-com window has no gold sleeve.

## Simplifications and gaps (read before using the numbers)
* USD ETF/index proxies, so no currency effects; ETF adjusted closes include dividends, **^SOX and ^RUT are price indices**, the **benchmark (MSCI ACWI price index) excludes dividends** and therefore understates the benchmark's total return by roughly 2 %/yr – "return vs benchmark" is flattered; compare the variants with each other.
* **One US-CAPE dial for all regions** (no regional CAPE history is freely available); the overflow sleeve is proxied by the Russell 2000 (not small-cap *value*); XEON by accrual of the 13-week T-bill yield.
* Several sleeves are **weak proxies** (utilities for grid, a REIT fund for data centres, materials for copper/rare earths, Germany+UK for Europe). BTC exists only from 2014-09; uranium from 2010-12; India from 2008-03; EM from 2003-04. A sleeve is used in a window only if it has ≥ 372 days of history before the window start; the rest are dropped and the weights renormalised (table below).
* Gold futures series is a continuous unadjusted front-month contract until 2004-11-18, then GLD (chained).
* Windows start fully deployed (launch rule) with SEK-equivalent 1,000,000 and 10,000/month parked contributions; overlapping windows (W7, W8) are not independent. The robustness statistics use only the six non-overlapping windows W1–W6 without BTC.

## Windows and sleeves
| Window | BTC | Period | Sleeves used | Dropped (no data) |
|---|---|---|---|---|
{{WINDOWS}}

## Results (portfolio proxy vs benchmark proxy; CAGR = annualised TWR; trough→recovery = trading days from the max-drawdown trough back to the previous peak)
| Window | BTC | Var | CAGR % | Vol % | Max DD % | Trough→recovery | CAGR − bench (pp) | Bench CAGR % / max DD % |
|---|---|---|---|---|---|---|---|---|
{{ROWS}}

## Robustness statistics (W1–W6, no BTC; Δ vs A; "regret" = distance to the best variant in that window)
{{STATS}}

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
