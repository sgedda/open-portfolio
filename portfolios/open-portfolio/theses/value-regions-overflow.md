# Theme: Overflow into the cheapest regions – small-cap value (no strategy weight; 19.8 % of NAV today; caps ZPRV 10 %, AVWS 12 %, ZPRX 8 %)

## Idea
The dial holds money back where valuation is high. Instead of letting cash exceed 20 % (XEON cap), the excess goes to the cheapest-valued places on the same CAPE source: small-cap value in the US, globally and in Europe. It is "somewhere cheap" rather than "nowhere".

## Valuation evidence (Research Affiliates CAPE via Portfolio Lab, as of 2026-11-30, fetched 2026-12-10 09:25)
| Region | CAPE | Percentile of own history | Instrument |
|---|---|---|---|
| US Small | 18.0 | **17.3** (cheap) | SPDR MSCI USA Small Cap Value Weighted (ZPRV), IE00BSPLC413, TER 0.30 %, EUR 951 m |
| Developed Markets Small | 23.6 | **31.6** (cheap) | Avantis Global Small Cap Value UCITS ETF (AVWS), IE0003R87OG3, TER 0.39 %, EUR 1,504 m, **active** (launched 2024-09-25) |
| Dev ex US Small (proxy for Europe small value) | 22.1 | **31.6** (cheap) | SPDR MSCI Europe Small Cap Value Weighted (ZPRX), IE00BSPLC298, TER 0.30 %, EUR 808 m |
For comparison: US large 38.0 (97.5th), Europe 20.4 (80.3rd), EM 20.5 (83.3rd), Japan 26.2 (43.8th).

## Allocation rule
Eligible if the region's percentile is below 60; weights ∝ (60 − percentile); caps 10 / 12 / 8 %. Today: ZPRV 8.5 %, AVWS 5.65 %, ZPRX 5.65 % of NAV. Overflow is the **first money sold** to fund drop tranches, fear tranches and dial deployments (rulebook §6).

## What would prove it wrong (falsification)
1. The regions' percentiles rise above 60 (they are no longer "cheap"): they stop receiving overflow automatically.
2. A fund fails the liquidity test (< EUR 250 m) or changes its index/strategy.
3. AVWS: active management – if its tracking against the Avantis global small-cap value index/benchmark deviates materially or the fund closes, review.
4. Small-cap value underperforms the ACWI by more than 10 pp over three consecutive years *(our choice)* → review the whole sleeve.

## Honest risks
Value and small caps had long weak spells; cheap can stay cheap (value trap); the CAPE proxies are imperfect (ZPRX uses a "Dev ex US Small" reading); **in the 12-month hindsight this sleeve lagged the benchmark**; AVWS has ~14 months of history; the overflow money is still equity risk (equity share ≈ 80 % on day one).
