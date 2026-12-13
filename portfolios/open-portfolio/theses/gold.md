# Theme: Gold as a monetary hedge (strategy weight 10 %, cap 15 % of NAV; not dialled – always at full weight)

## Thesis
Gold has been a store of value for thousands of years and carries no issuer risk. It tends to hold up when confidence in currencies, bonds or governments is shaken and when real interest rates fall. It is the portfolio's "different weather" asset (Dalio's All Weather idea, see `strategy.md`): it earns its place by *not* moving with equities when something unexpected happens. Central-bank buying has been a significant source of demand in recent years (World Gold Council reports – to be re-verified each quarter).

## What would prove it wrong (falsification) – any one triggers "under review"
1. **Diversifier claim fails:** rolling **3-year** correlation of daily returns with MSCI ACWI above **0.5** *(our choice)* (today's 1-year correlation: **0.41**).
2. **Official demand reverses:** central banks are net *sellers* of gold on a full-calendar-year basis (World Gold Council *Gold Demand Trends*).
3. **Vehicle failure:** the ETC's physical backing is impaired or its price deviates from spot gold by more than 1 % for an extended period (issuer reports).
A price fall is **not** a falsification: the drop-buying rule exists for that.

## Sizing rationale
* 10 % (raised from 7 % in v2: fewer, bigger bets; gold is the only non-equity diversifier we hold besides the reserve). With Bitcoin the "monetary hedge" group is capped at 25 % (8 % + 10 % = 18 % target). Part of the §7 volatility-harvest basket; 1-year correlation with Bitcoin 0.33, with the benchmark 0.40.
* Gold's own volatility (1-year **26.9 %**, 2.0 × the benchmark) is high for a "safe" asset, so the trigger is a wide 19.8 %.
* Data now: **23.3 % below its 52-week high**, so T1 is crossed at launch. It is down about 4 % over 12 months (price in EUR).
* Gold earns no income: it only works through price changes – a real cost of holding in a long bull market for stocks.

## Instrument
| | |
|---|---|
| Name | Invesco Physical Gold ETC |
| ISIN | IE00B579F325 |
| Ticker / exchange / currency | 8PSG, Xetra, EUR (SGLD on London USD / Amsterdam EUR) |
| TER | 0.12 % |
| Backing | Physical gold (ETC, not a UCITS fund) |
| Size | ≈ EUR 24.7 bn (justETF, 2026-12-10) |

## Honest risks
No cash flows; long periods of flat or falling prices; currency effects for a SEK investor; ETC issuer risk (physical backing mitigates).

## Update 2026-12-13 — inflation CPI doesn’t show / purchasing power vs assets

Gold’s **monetary hedge** role includes the idea that when **money and credit expand** but **measured CPI** stays moderate (e.g. during productivity waves), **real purchasing power versus assets** can still erode — because CPI baskets **do not track** equities, housing, or bullion. The **federal debt ÷ GDP** chart below (FRED **GFDEGDQ188S**, pinned in-repo) illustrates a related long-run pressure: debt rising through cycles and incentives for **financial repression** that hurt cash savers. **Long-term** story only — not when to buy; single tightening episodes can still draw gold and Bitcoin down sharply (Bitcoin about **−77 %** in the 2022 daily peak-to-trough on pinned FRED data), so the sleeve stays **size-limited** and **tranched** like other hedges. Independent checks such as the MIT Billion Prices Project lineage (online scrape vs official CPI) suggest **deliberate CPI understatement** is **mostly not** what the data show; the portfolio-relevant point is that **CPI ≠ asset inflation**.

**What would prove this part wrong (any one):** sustained **disinflation with tight money** where gold fails to diversify (correlation with equities rises per our falsification rule); or **loose liquidity that does not lift real assets** (gold flat in nominal terms while credit grows — hedge narrative breaks for this sleeve).
