# Theme: Bitcoin as a monetary hedge (target 8 %, cap 12 %)

## Thesis
Bitcoin is a scarce, non-sovereign digital asset: its protocol limits total supply to 21 million coins, nobody can print more, and it can be held without a bank. If more investors treat it as "digital gold" – a store of value against currency debasement and monetary stress – and access via regulated exchange-traded products keeps widening, demand can outgrow the fixed supply. It is the most unconventional holding here and is sized as a bounded, deliberately volatile bet.

## What would prove it wrong (falsification) – any one triggers "under review"
1. **Hedge claim fails:** the rolling **3-year** correlation of daily returns with MSCI ACWI stays **above 0.6** *(our choice)* – then it is just another risk-on asset, not a hedge, and the sleeve is halved. (Today's 1-year correlation: **0.49**; with Nasdaq-100: 0.47.)
2. **Protocol or custody failure:** a successful attack on Bitcoin's consensus/security, or a loss/insolvency event at the ETP's custodian or issuer that impairs the backing.
3. **Access:** a ban or de-facto prohibition on holding exchange-listed Bitcoin products in the EU/Sweden.

## Sizing rationale
* 8 % target, **hard cap 12 %** (also within the 25 % Bitcoin + gold cap); Bitcoin is not dialled – always at its full 8 %. The aim: a position big enough to matter if it works, small enough that a −50 % fall costs ~4 % of the portfolio.
* Volatility is extreme (1-year **42.8 %**, 3.2 × the benchmark; the trigger is at the 30 % cap, and T3 at −60 %).
* Data now: **52.4 % below its 52-week high** (T1 and T2 already crossed at launch). It is down about 49 % over the last 12 months. On launch day the crossed **T1** is bought; under v2.2 (trend-filter variant B) the crossed **T2** (≈ SEK 16,000) waits until BTCW closes above its 200-day average (see `proposal.md`); the launch allocation is otherwise fully deployed. Part of the §7 volatility-harvest basket (1-year correlation with gold 0.33, with EM 0.42, with semiconductors 0.38).

## Instrument
| | |
|---|---|
| Name | WisdomTree Physical Bitcoin (ETP – exchange-traded product, not a UCITS fund) |
| ISIN | GB00BJYDH287 |
| Ticker / exchange / currency | BTCW, London Stock Exchange, **USD** (also Xetra WBIT EUR, Euronext Paris WBTC EUR, Amsterdam BTCW USD, SIX) |
| TER | 0.15 % (justETF, 2026-12-10) |
| Backing | Physically backed (the issuer holds the Bitcoin with a custodian) |
| Size | ≈ EUR 0.9 bn (justETF, 2026-12-10) |

**Data note:** the Paris and Amsterdam price series on Yahoo contain an unadjusted jump (see `volatility.md`); the London series is clean and is used.

## Honest risks
Can fall 70–80 % (it has done before); no cash flows to value; regulatory change; ETP issuer/custodian counterparty risk (physical backing reduces, but does not remove, it); it is an ETP, not a UCITS fund (different investor-protection regime; PRIIPs KID applies). Tax treatment for Swedish investors differs from funds – not covered here.

## Update 2026-12-13 — inflation CPI doesn’t show / purchasing power vs assets

Part of the **monetary hedge** story is not “CPI will spike” but that **broad money and credit can grow faster than the goods-and-services basket in CPI**, while **asset prices** (equities, housing, gold, bitcoin) absorb liquidity. Rising **federal debt ÷ GDP** (pinned FRED **GFDEGDQ188S** chart below) fits the same long-run theme: debt tends to climb across cycles, and governments may prefer **financial repression** (nominal rates below inflation) over abrupt fiscal consolidation — eroding savers’ purchasing power. That is a **long-horizon** argument, not a timing call; a tightening year can still crush hedge assets on the order of **50–80 %** (Bitcoin about **−77 %** in the 2022 daily peak-to-trough on pinned FRED data), which is why Bitcoin stays **capped** and bought in **tranches**. CPI excludes owner-occupied housing and financial assets, so purchasing power measured in **stocks, shelter, or hard assets** can fall even when headline CPI looks tame. Claims that official CPI is **deliberately understated** are **mostly not supported** by independent online-price panels (e.g. MIT Billion Prices Project / PriceStats work); the stronger market point is narrower: **CPI is not an asset-price index**.

**Honest caveat:** Bitcoin has so far traded more like a **liquidity / cheap-money** asset than a steady CPI hedge — it fell sharply when policy tightened in 2022 (pinned FRED **CBBTCUSD** daily: **−76.7 %** from **$67,510** on **2021-11-08** to **$15,756** on **2022-11-21**). That is a key reason the sleeve stays at **8 % target with a 12 % hard cap**, not dialled up.

**What would prove this part wrong (any one):** measured goods/services **inflation falls while policy stays tight** and Bitcoin still acts as a simple CPI hedge (i.e. it de-couples from liquidity); or **asset prices stagnate despite expanding money/credit** (liquidity channel broken for Bitcoin and peers).
