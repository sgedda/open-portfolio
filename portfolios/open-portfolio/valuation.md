# Valuation dial – data, method and today's readings (per region)

*Draft v2, pre-launch. Fictional/educational portfolio – not investment advice. Generated with `engine/fetch_cape.py` (US), `engine/fetch_regional_valuation.py` (other regions), and `engine/engine.py` (dial maths).*

## 1. Sources and fetches
| Group | Source | Fetched (Europe/Stockholm) | Notes |
|---|---|---|---|
| **US** | Robert J. Shiller, *US Stock Price, Earnings and Dividends as well as Interest Rates and CAPE since 1871*, `ie_data.xls`, via shillerdata.com | **2026-12-10 09:05** | Monthly; latest row is a partial month. Percentile = share of the trailing 360 months with CAPE ≤ today's. No explicit licence text found → derived readings only. |
| **Europe, Japan, EM, India, All Country, small-cap regions** | **Research Affiliates CAPE (52 markets) as republished by Portfolio Lab**, `https://www.portfoliolab.app/tools/global-cape-valuations`; page states "Research Affiliates, as of November 30, 2026" | **2026-12-10 09:25:31+01:00** | Gives CAPE, the percentile of the current CAPE within that market's own history, historical median and min–max. Third-party republication; licence unclear → we publish derived readings only and the raw HTML stays local (the local data cache (`valuation/regional/`)). |
| Cross-check | **Siblis Research**, CAPE by country, `https://siblisresearch.com/data/cape-ratios-by-country/` (Nov 2026; different methodology; CC attribution allowed for its chart) | same fetch | Japan 30.9 (Nov 2025: 29.7), Germany 22.7, France 19.6, UK 19.3, India 31.3 (35.5), US 34.9 (36.1), China 16.3. Levels are not comparable with Research Affiliates', so only the ordering is used as a sanity check. |

## 2. Method
1. For each group read CAPE and its percentile (US: Shiller, trailing 30 years, month M−2 on the first trading day; others: percentile as published, full own history).
2. Map percentile → region dial d: < 20 → 95 %; 20–40 → 85 %; 40–60 → 70 %; 60–80 → 60 %; ≥ 80 → 50 % (rulebook §5.2).
3. Invested share I = clamp( Σ strategy weight × d + Bitcoin/gold weight (18 %, undialled) + drawdown boost, 50 %, 95 %). Targets are scaled by a common factor when the boost applies.
4. Unallocated share = 1 − I → XEON (≤ 20 %) + overflow into regions with percentile < 60, weighted by (60 − percentile), subject to caps.

## 3. Today's readings
| Market | CAPE | Percentile (own history) | Hist. median | Hist. range | Label (as published) |
|---|---|---|---|---|---|
| US Large (RA cross-check; the dial uses Shiller) | 38.0 | 97.5 % | 16.6 | 4.7–45.6 | Expensive |
| Europe | 20.4 | 80.3 % | 17.3 | 6.6–39.5 | Expensive |
| Europe ex UK | 21.7 | 73.0 % | 19.3 | 10.1–50.8 | Expensive |
| Japan | 26.2 | 43.8 % | 30.0 | 15.8–92.0 | Fair |
| Emerging Markets | 20.5 | 83.3 % | 15.5 | 11.6–32.4 | Expensive |
| India | 33.1 | 82.8 % | 23.2 | 15.8–50.3 | Expensive |
| All Country | 29.9 | 86.8 % | 23.3 | 12.5–44.1 | Expensive |
| Developed Markets Large | 31.7 | 88.5 % | 24.4 | 12.5–44.1 | Expensive |
| US Small | 18.0 | 17.3 % | 21.1 | 12.4–28.1 | Cheap |
| Developed Markets Small | 23.6 | 31.6 % | 25.3 | 19.2–31.0 | Cheap |
| Dev ex US Small | 22.1 | 31.6 % | 24.9 | 18.4–30.7 | Cheap |
| China (information only) | 11.8 | 21.1 % | 14.8 | 7.7–47.6 | Cheap |

**US (the dial's source): CAPE Nov 2026 = 38.37; trailing-30-year percentile 89.7 % (Oct 2026: 93.3 %, the month the lag rule uses on 2026-12-08)**; benchmark drawdown 4.3 % (no boost). Full-history percentile 97.9 %, 40-year 92.3 %, 50-year 93.8 %.

| Dial group | Instruments | Percentile | d | Strategy weight | Contribution |
|---|---|---|---|---|---|
| US | CSPX, CNDX, VVSM, GRID, VPN, NUKL, HEAL | 93.3 (Oct) / 89.7 (Nov) | 50 % | 52 % | 26.0 pp |
| Europe | EUNK | 80.3 | 50 % | 7 % | 3.5 pp |
| Japan | IJPA | 43.8 | 70 % | 6 % | 4.2 pp |
| Emerging Markets | EIMI | 83.3 | 50 % | 6 % | 3.0 pp |
| India | NDIA | 82.8 | 50 % | 5 % | 2.5 pp |
| All Country | COPX | 86.8 | 50 % | 6 % | 3.0 pp |
| Undialled | BTCW 8 + SGLD 10 | – | 100 % | 18 % | 18.0 pp |
| **I** | | | | 100 % | **60.2 %** |

Overflow (39.8 % unallocated − 20 % XEON = **19.8 %**): ZPRV (US Small, 17.3rd pct) 8.5 %, AVWS (Developed Markets Small, 31.6th) 5.65 %, ZPRX (Dev ex US Small, 31.6th) 5.65 %.

**Sensitivities:** Europe sits 0.3 percentile points above the 80 line (d would be 60 % below it; I +0.7 pp). The US result (50 %) does not depend on window length. Percentile definitions differ (US: 30-year window; others: full history) – a known inconsistency.

## 4. Limits, stated plainly
* **No free monthly history** of non-US CAPE was found. The hindsight in `strategy.md` therefore holds the non-US readings at the 2026-11-30 values for the whole window (look-ahead). Going forward the script stores each month's reading, which builds the history.
* **Licensing:** Portfolio Lab republishes Research Affiliates data; no licence text found. Derived readings only; check before launch (alternative: ask Research Affiliates/Portfolio Lab for permission).
* **Proxies:** "Europe small value" has no CAPE series → ZPRX uses "Dev ex US Small"; AVWS (global) uses "Developed Markets Small"; COPX (global miners) uses "All Country".
* **CAPE caveats:** a slow signal for 10-year returns; sensitive to changes in accounting and earnings cycles; a market low in its own range is not necessarily cheap in absolute terms (Siblis's own warning about China).
* **How often the US "expensive" band occurs:** percentile ≥ 80 % in 46.8 % of months since Dec 1996 (30.8 % of all months with a full window; the local data cache (`valuation/cape_monthly.csv`)).

## 5. Other inputs considered (not used)
MSCI ACWI trailing P/E 19.52 / forward 14.80 (MSCI page, as of 2026-11-30, seen via search 2026-12-10); iShares ACWI ETF page P/E 17.22 (2026-12-08): point values without history, so no percentile. S&P 500 Semiconductors forward P/E 14.7 on 2026-10-30 vs ≈ 33 a year earlier (LSEG via Benzinga, 2026-11-02) is used only in the AI thesis, not in the dial.
