# Open Portfolio – Rulebook v2.3

> **Drafting note (2026-12-10, pre-launch):** this is still pre-launch drafting; **v2.2 is the version that will be published at launch** (see `ledger/changelog.md`). Sebastian's decisions of 2026-12-10 are built in: start capital SEK 1,000,000; SEK 10,000 per month; invested-share dial 50–95 %; tranches that are already crossed are bought on launch day (v2.2: except a crossed T2/T3 below its 200-day average); Bitcoin 8 %; name *Open Portfolio* (openportfolio.se); disclosure Version B. New in v2: **per-region valuation dial, reserve cap of 20 % with overflow into the cheapest regions, fewer/bigger bets (merged energy theme, AI infrastructure as the largest satellite), VIX fear tranche, volatility-harvest rebalancing, crash playbook.** **v2.1 (Sebastian, 2026-12-10 – history; trend filter superseded by v2.2):** (1) the **200-day trend filter was removed entirely** *(no longer the current rule – see v2.2 variant B below)*; (2) the **monthly SEK 10,000 contribution always goes into the reserve (XEON) first and is deployed only when a buy signal fires** – a drop tranche, the regional dial rising, the VIX fear tranche, or a rebalancing (§6a) *(still current in v2.2)*; (3) launch day follows the fully deployed allocation (previously the "waived" column, ≈ 80 % risk assets) *(still current in v2.2)*. All strategy parameters are also in `portfolio.config.yaml`, which the engine reads. **v2.2 (2026-12-10, pre-launch – current):** Sebastian delegated the trend-filter choice ("change in the best way, not based on just this year"): **variant B is official** – **T1 always buys**; **T2, T3 and the VIX fear tranche** require the instrument's close **above its 200-day simple moving average**, otherwise they **wait** until the first close above it or are **dropped** on unwind (§4, §4a). Monthly contributions still park in XEON until a buy signal. Deliberately **not** included: bigger deep tranches and any "crowding" cap adjustment (parked in `strategy.md`, "considered for later").

> **Fictional, educational.** Open Portfolio is a *paper-money* portfolio run by an AI on behalf of Sebastian Gedda. No real money is invested and nothing here is investment advice. See `compliance.md` for the disclaimer shown on every page.
>
> Rules change **only** through dated entries in the public changelog, each with a reason. History is never rewritten (§13).

---

## 1. Goal and how we keep score

* **Goal:** beat the MSCI ACWI (measured with the iShares MSCI ACWI UCITS ETF, see `benchmark.md`) by a wide margin – we *aim* for roughly **2× the benchmark's return over a full market cycle**.
* **"Full cycle"** = at least 5 years *and* at least one benchmark drawdown of 20 % or more followed by recovery to a new high.
* **Scoreboard (portfolio and benchmark, identical monthly contributions on identical dates):**
  * **Time-weighted return (TWR):** measures the *strategy*. Daily chain: r_t = (V_t − CF_t) ÷ V_(t−1) − 1, where V is the end-of-day value after that day's trades and trading costs, including the contribution CF_t, which arrives at the close (so it earns nothing on its first day). TWR = Π(1 + r_t) − 1; on launch day the factor is V_0 ÷ launch capital (so launch costs are visible). *(Clarification of the v1 wording; same idea.)* Annualised TWR = (1 + TWR)^(365 ÷ days) − 1.
  * **Money-weighted return (XIRR):** measures the *investor's* experience: the rate r solving Σ CF_i ÷ (1 + r)^(days_i ÷ 365) = 0 with the starting capital and each contribution as negative flows and the current value as a positive flow.
  * Also shown: value ÷ total contributed − 1, excess return in percentage points (TWR and XIRR), and return multiple (only while the benchmark return is positive).
  * **Dial caveat:** the dial keeps part of the portfolio in reserve/overflow, so in a rising market the portfolio can lag a fully invested benchmark. This is a stated trade-off.
* **Honest expectation:** 2× without leverage, shorting or options is *very* ambitious. The portfolio may trail the benchmark for years; that is a legitimate, publishable outcome. One year of data means nothing.

## 2. What may – and may not – be held

**Allowed:** liquid, exchange-traded UCITS ETFs, plus physically backed ETCs/ETPs for gold and Bitcoin, listed on Xetra, London, Euronext, Nasdaq Stockholm or SIX. Long only.

**Never allowed:** leverage or leveraged/inverse products, short positions, options/futures, single stocks, unlisted or illiquid instruments, structured notes, and instruments whose provider could not be named and checked. No borrowing: cash can never go below zero.

**Liquidity test for a new instrument:** fund size ≥ EUR 250 m *and* a listing on a major exchange with daily volume. Failing it needs a changelog entry. *(Checked 2026-12-10 via justETF: all holdings pass; the smallest is the Global X Data Center REITs fund VPN at ≈ EUR 311 m – only just, so its cap is small.)*

## 3. Structure and target weights

**Pre-launch target weights.** The table below is an **illustrative snapshot**: strategy weights scaled by the invested-share dial **I = 60.2 %** using the valuation readings in §5.3 (pre-launch). It is **not** the live portfolio after launch trades, cross tranches, or the trend filter. For **actual weights from the append-only ledger**, use the public site **Holdings** page (`/holdings`).

Two layers: the **strategy mix** (below, sums to **100 %**) says how the *risk part* is split; the **dial** (§5) says how much of the portfolio is in the strategy mix at all (range 50–95 %). Target weight of an instrument in NAV = strategy weight × its region's dial (§5) × a common scaling factor (1.0 unless the drawdown boost applies). Bitcoin and gold have no valuation signal: they are always at their full strategic weight.

| Role | Instrument (ticker, Xetra unless noted) | Valuation group | Strategy weight | Position cap (NAV) | Pre-launch target at dial I = 60.2 % (NAV) |
|---|---|---|---|---|---|
| Core | iShares Core S&P 500 (CSPX / SXR8) | US | 14 % | 25 % | 7.0 % |
| Core | iShares Nasdaq 100 (CNDX / SXRV) | US | 6 % | 12 % | 3.0 % |
| Core | iShares Core MSCI Europe Acc (EUNK) | Europe | 7 % | 12 % | 3.5 % |
| Core | iShares Core MSCI Japan IMI (IJPA / EUNN) | Japan | 6 % | 10 % | 4.2 % |
| Core | iShares Core MSCI EM IMI (EIMI / IS3N) | EM | 6 % | 11 % | 3.0 % |
| **Satellite – AI infrastructure (largest theme, 26 %)** | VanEck Semiconductor (VVSM) | US | 13 % | 20 % | 6.5 % |
| | First Trust Nasdaq Clean Edge Smart Grid Infrastructure (GRID) – power/grid/electrification | US | 6 % | 10 % | 3.0 % |
| | Global X Data Center REITs & Digital Infrastructure (VPN / V9N) | US | 3 % | 6 % | 1.5 % |
| | VanEck Uranium and Nuclear Technologies (NUKL) – nuclear power for data centres | US | 4 % | 8 % | 2.0 % |
| Satellite – energy-transition materials (merged copper + rare earths theme) | Global X Copper Miners (COPX / 4COP) – the theme's single instrument | All-country | 6 % | 10 % | 3.0 % |
| Satellite – longevity & healthcare innovation | iShares Healthcare Innovation (HEAL / 2B78) | US | 6 % | 10 % | 3.0 % |
| Satellite – emerging growth | iShares MSCI India (NDIA / QDV5) | India | 5 % | 9 % | 2.5 % |
| Satellite – Bitcoin | WisdomTree Physical Bitcoin (BTCW, London USD) | none | **8 %** | 12 % | 8.0 % |
| Satellite – gold | Invesco Physical Gold ETC (SGLD / 8PSG) | none | 10 % | 15 % | 10.0 % |
| **Strategy mix total** | | | **100 %** | | **60.2 %** (= dial-scaled strategy share of NAV in this illustration) |
| Overflow sleeve (§6) | SPDR MSCI USA Small Cap Value (ZPRV) | US small | 0 % | 10 % | 8.5 % |
| | Avantis Global Small Cap Value (AVWS) | DM small | 0 % | 12 % | 5.65 % |
| | SPDR MSCI Europe Small Cap Value (ZPRX) | Dev ex-US small | 0 % | 8 % | 5.65 % |
| Reserve | Xtrackers II EUR Overnight Rate Swap (XEON) | – | 0 % | **20 %** | 20.0 % |
| **Total** | | | | | **100 %** |

*Illustrative only (§5.3, I = 60.2 %):* XEON is **capped at 20 %** of NAV; the **39.8 %** unallocated at this dial level is split **XEON target 20 %** plus **overflow 19.8 %** in ZPRV / AVWS / ZPRX per §6 (water-filling by cheapness). Launch-day ledger weights differ (e.g. higher risk-asset share after cross tranches); see **Holdings** (`/holdings`).

ISIN, TER, listings: `universe.csv`. Why each satellite: `theses/`. Rare earths (REMX) from v1 was dropped: copper and rare earths are now one theme with one instrument, so the bet is bigger and simpler (see `theses/energy-transition-materials.md`).

### Caps (checked every trading day)
* **Per position:** the cap column above. Above its cap → trimmed to the cap at the next fill.
* **Per theme (all positions together):** **AI infrastructure 32 %**; energy-transition materials 10 %; longevity 10 %; Bitcoin 12 %; gold 15 %; India 9 %.
* **Group caps:** satellites together ≤ 65 %; Bitcoin + gold ≤ 25 %; CNDX + VVSM (US tech) ≤ 32 %.
* Caps are absolute shares of NAV. At a low dial the scaled targets are far below the caps; caps bind only after strong outperformance or tranche buying.

## 4. The drop-buying rule ("buy big drops, but in steps")

*Educational backtests (not the live ledger): the site [Crash lab](/crash-lab) replays these mechanics on historical equity stand-ins for 2000, 2008, COVID and 2022 — clearly labelled hypothetical.*

**Reference high.** For every strategy instrument: the highest *daily closing price* of the last **52 weeks (252 trading days)** on its listing in the listing currency.
**Drawdown** = 1 − close ÷ 52-week high.

**Trigger** (what counts as a "big" drop for that instrument):

> **trigger = clamp( 10 % × (instrument 1-year volatility ÷ benchmark 1-year volatility), floor 8 %, cap 30 % )**

* Volatility = standard deviation of daily log returns over the last year × √252, from real closes. Benchmark = the ACWI ETF on Xetra.
* **Refresh:** volatilities and triggers are recalculated on the first trading day of each quarter and **frozen** until the next refresh. Current values: `volatility.md`.

**Tranches (never all at once).**

| Level | Fires when drawdown ≥ | Buy size (share of the instrument's *dial-scaled target*) |
|---|---|---|
| T1 | 1.0 × trigger | +15 % |
| T2 | 1.5 × trigger | +20 % |
| T3 | 2.0 × trigger | +25 % |

Total possible extra per instrument = +60 % of its dial-scaled target (unchanged from v1 – sizes and thresholds were **not** made bigger).

**Execution details**
* Signal after the Xetra close; the paper fill is at the **next trading day's close**. **Exception – launch day:** tranches that are already crossed on the launch-day close are bought at that same close (Sebastian's decision) – subject to the v2.2 trend filter for T2/T3 (below).
* A level fires **once per cycle** and re-arms only after the unwind (§8b: drawdown back to ≤ 0.25 × trigger).
* **Funding order (v2.2, matches the engine):** (1) XEON; (2) only if XEON cannot cover the amount, overflow holdings (§6), the least cheap first, never one that is itself at/below its own trigger. Reserve zones in §6 apply. If nothing can pay, the tranche is skipped, not postponed.
* Tranches apply to the strategy instruments (not to the overflow sleeve or XEON). A tranche may push the invested share above the dial target; that is intended. It never overrides caps.
* When planning or executing a tranche, the engine **clips buy size** to remaining **position** and **theme** cap headroom (it does not plan buys above those limits).
* **Trend filter for deeper tranches (v2.2, official since 2026-12-10, pre-launch; "variant B" of the multi-decade robustness test, `longrun-trend-test.md`):**
  * **T1 always buys** (no trend condition).
  * A **T2 or T3** signal, and each instrument's part of a **VIX fear tranche** (§4a), is executed only if the instrument's close is **above its 200-day simple average**. Otherwise it **waits**: it is checked again at every close and executed at the first close above the 200-day average. It is **dropped (not postponed further)** if the tranche cycle unwinds (§8b: drawdown back to ≤ 0.25 × trigger) or, for fear tranches, if the VIX closes below 20.
  * **Not filtered:** T1, the launch-day target allocation, dial deployments, basket rebalancing, contributions, trims.
  * **Launch day:** already-crossed T2/T3 below their 200-day average wait like any other (today: the Bitcoin T2, ≈ SEK 16,000). The money stays in the launch allocation: on launch day the overflow sleeve (small-cap value) is filled from XEON above its target, so it takes up the amount and the invested share stays ≈ 80 %.
  * **Monthly contributions** are unchanged: they park in XEON until a buy signal; a waiting T2/T3/fear tranche is not yet executed, so it does not spend parked money.
  * **Why:** Sebastian delegated the choice on 2026-12-10 ("change in the best way, not based on just this year"). Across six non-overlapping windows since 2000 and five forward-looking scenarios, B was the most robust variant that keeps every first tranche and every deployment immediate; the old filter on all buys (variant C) was clearly the least robust. The evidence for B over no filter (A) is weak; the change is not based on the last 12 months (in that window B trails A by 0.18 pp TWR). See `strategy.md` §5b.
  * Config: `trend_filter.enabled: true`, `variant: B`, `ma_days: 200`.

### 4b. Valuation brake (v2.3, forward from 2026-12-13)
While the portfolio's **invested share** (NAV minus the XEON reserve sleeve, as a % of total NAV) is **above** the **§5 invested-share dial target** *I*, each **drop tranche buy (T1–T3)** is executed at **half** the nominal size in the §4 table (same triggers and funding order; fear tranches §4a **unchanged**).
* **Why:** On 2026-12-13 the fictional ledger showed ~80 % invested versus a CAPE dial target ~60 % while rule stance still read strong "Buying" from cross-threshold drop signals — the brake trims **how much** drops buy when valuation already has us above the dial, without cancelling signals.
* **Config:** `valuation_brake.enabled: true` in `portfolio.config.yaml` (effective from the dated changelog entry; past ledger lines are not rewritten).

### 4a. The fear tranche (VIX) – extra buy when measurable panic peaks
* **Signal:** Cboe **VIX** daily close (free, official history: `https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv`, fetched 2026-12-10; last row 2026-12-09 = 20.73). VSTOXX had no free feed we could fetch (Yahoo returned "not found") and CNN Fear & Greed blocks automated requests (HTTP 418), so **neither is used**.
* **Thresholds (fixed, calibrated on 2016-12-12 to 2026-12-09 = 2,546 trading days; recalibrated only via changelog):**

| Level | VIX close ≥ | Percentile in that decade | Days at/above in that decade | Extra buy (share of dial-scaled target) |
|---|---|---|---|---|
| F1 | 28 | 91.3 % | 221 | +5 % |
| F2 | 35 | 97.6 % | 62 | +10 % |
| F3 | 45 | 99.0 % | 26 | +15 % |

* **Applies to** equity-like strategy instruments only (everything except Bitcoin and gold); fill at the next Xetra close; same funding order, zones, caps and "once per episode" logic as §4. Maximum extra +30 % of target on top of the drop tranches.
* **Unwind:** when the VIX closes below **20** (68th percentile of the same decade) the fear units are sold at the next close and the levels re-arm; proceeds go to the reserve (§6).
* *In the 12-month hindsight (`strategy.md` §5) F1 was bought on 2026-03-10, 2026-11-06 and 2026-11-20 and F2 on 2026-11-23 (VIX 35.89 on 2026-11-20); the fear units were sold again on 2026-04-10, 2026-11-10 and 2026-12-02.*

## 5. The invested-share dial – per-region valuation

**Idea.** The more expensive a region is relative to its own history, the less of the strategy weight sits in it; the money waits in the reserve or, above the reserve cap, goes into cheaper places (§6). At least **50 % stays invested** (clamp); in practice the floor is higher because Bitcoin and gold (18 % of the mix) are not dialled (§5.2).

### 5.1 Valuation inputs (real, free, citable)
| Group | Used for | Source and measure | Percentile definition |
|---|---|---|---|
| **US** | CSPX, CNDX, VVSM, GRID, VPN, NUKL, HEAL | **Shiller CAPE** (shillerdata.com, `ie_data.xls`); `engine/fetch_cape.py` | trailing 30 years (360 months); month M−2 is the latest used on the first trading day (conservative lag) |
| Europe | EUNK | **Research Affiliates CAPE "Europe"** as republished by Portfolio Lab (`https://www.portfoliolab.app/tools/global-cape-valuations`, "as of 30 Nov 2026") | percentile of the current CAPE within that market's own history, as stated on the page |
| Japan | IJPA | same, "Japan" | same |
| EM | EIMI | same, "Emerging Markets" | same |
| India | NDIA | same, "India" | same |
| All country | COPX (global miners) | same, "All Country" | same |
| Overflow reference | ZPRV / AVWS / ZPRX | same: "US Small", "Developed Markets Small", "Dev ex US Small" | same |

`engine/fetch_regional_valuation.py` stores the table (the local data cache (`valuation/regional/regional_cape.csv`)) and the raw HTML with the fetch time. **Cross-check:** Siblis Research CAPE by country (`siblisresearch.com/data/cape-ratios-by-country/`, Nov 2026, different methodology, levels not comparable): Japan 30.9 (+1.3 y/y), Germany 22.7, France 19.6, UK 19.3, India 31.3 (−4.2 y/y), US 34.9 – same ordering of cheap vs. expensive.

**Limitations (published, not hidden):** (1) Portfolio Lab is a third-party republication of Research Affiliates data; no licence text found → we publish only the derived readings and cite it; check before launch. (2) No free *monthly history* for non-US regions → the 12-month hindsight holds non-US readings constant (a look-ahead). (3) US uses a 30-year window, the others each market's full history – a known inconsistency (US full-history percentile would be even higher: 97.9 %). (4) Single-country proxies: no free CAPE exists for "Europe small value", so ZPRX uses "Dev ex US Small". (5) CAPE is a slow, noisy timing tool; it says something about 10-year returns, nothing about next year.

### 5.2 The mapping
| Percentile | Region is… | Region dial d |
|---|---|---|
| below 20 % | cheap | **95 %** |
| 20–40 % | below average | **85 %** |
| 40–60 % | average | **70 %** |
| 60–80 % | above average | **60 %** |
| 80 % and above | expensive | **50 %** |

**Invested share I = clamp( Σ (strategy weight × d of its region) + weight of undialled instruments (Bitcoin, gold) + drawdown boost, 50 %, 95 %)**.
Drawdown boost (benchmark ≥ 10 / 20 / 30 % below its 52-week closing high): **+5 / +10 / +15 pp**; the boost scales all dialled targets proportionally. Because Bitcoin and gold are always fully in, the effective minimum is 18 + 82 × 0.5 = **59 %** and the maximum 95 %.

### 5.3 Today's readings (fetched 2026-12-10 09:05–09:25 Europe/Stockholm; last Portfolio Lab data point 2026-11-30)
| Group | CAPE | Percentile | Band | d | Strategy weight | Contribution to I |
|---|---|---|---|---|---|---|
| US (Shiller; Oct-2026 month used 93.3 %, Nov-2026 latest 89.7 %) | 38.37 (Nov) | 93.3 / 89.7 | expensive | 50 % | 52 % | 26.0 pp |
| Europe | 20.4 | 80.3 | expensive (just) | 50 % | 7 % | 3.5 pp |
| Japan | 26.2 | 43.8 | average | **70 %** | 6 % | 4.2 pp |
| Emerging Markets | 20.5 | 83.3 | expensive | 50 % | 6 % | 3.0 pp |
| India | 33.1 | 82.8 | expensive | 50 % | 5 % | 2.5 pp |
| All country (COPX) | 29.9 | 86.8 | expensive | 50 % | 6 % | 3.0 pp |
| Bitcoin + gold (no signal) | – | – | – | 100 % | 18 % | 18.0 pp |
| **Invested share I** | | | | | | **60.2 %** (benchmark drawdown 4.3 % → boost 0) |

*Sensitivity:* Europe is 0.3 percentile points above the 80th line; one small move would lift its d to 60 % (+0.7 pp of I). Overflow reference: US Small CAPE 18.0 (17.3rd percentile, cheap), Developed Markets Small 23.6 (31.6th), Dev ex US Small 22.1 (31.6th). Japan is the only large region below the "expensive" line, and sits **higher (70 %) than the US (50 %)**, as intended.

### 5.4 How often and when it acts
* **Evaluated monthly**, first trading day (with the contribution, §6a).
* **Asymmetric:** if the applied invested share **I rises** by 5 pp or more (cheaper region / benchmark-drawdown boost) this is a **buy signal**: we deploy from XEON above its target, then overflow above its target (funding order §4/§6) into the gaps, pro rata to the gaps. Parked contributions (§6a) are available for this. If I falls: **no selling** by the dial; the invested share drifts down through profit-taking (§8). If I is unchanged, the monthly evaluation is **not** a buy signal: nothing is deployed and the contributions stay in XEON.
* A change of I is acted on only if it moves by **≥ 5 pp** from the last applied level (launch day always).
* **Red zone:** no dial deployments while the powder (XEON + overflow) is below the floor (§6).

## 6. The reserve and the overflow sleeve

* **XEON is capped at 20 % of NAV.** Reserve target = min(100 % − I, 20 %). *(Illustrative pre-launch example, same I = 60.2 % as §5.3 – not the live ledger: 39.8 % unallocated → XEON target 20 %, overflow 19.8 %.)*
* **Overflow** = whatever the dial leaves above the reserve cap. It is invested in the cheapest-valued eligible instruments: eligible only if their region percentile is **below 60** ("fair or cheaper"). Split ∝ (60 − percentile), subject to caps (water-filling): **ZPRV** (US small value; 17.3th pct) cap 10 %, **AVWS** (global small value; 31.6th) cap 12 %, **ZPRX** (Europe small value; proxy 31.6th) cap 8 %. *In the §3 illustration:* ZPRV 8.5 %, AVWS 5.65 %, ZPRX 5.65 %. If nothing is eligible or all are capped, the remainder stays in XEON (XEON may then exceed its 20 % target until a buy signal deploys parked cash).
* **Why small-cap value:** it is the cheapest corner of the market on the same CAPE source today, and it diversifies away from the expensive US mega-cap growth; it is **not** a free lunch – it lagged the benchmark in the hindsight window (see `theses/value-regions-overflow.md`).
* **XEON is the first source of funding; overflow is sold only for the shortfall (corrected 2026-12-10 to match the engine):** tranches (§4) and fear tranches (§4a) are paid from XEON first; only when XEON cannot cover the amount (XEON at its floor, i.e. empty) is overflow sold, highest valuation percentile first and never an instrument that is itself at its trigger. Dial deployments (§5.4) use only XEON *above* its target and, for any shortfall, overflow *above* its target. The powder zones below still limit the size of every purchase.
* **Parked contributions and the 20 % cap (v2.2):** monthly contributions go to XEON and stay there until a buy signal (§6a). XEON may therefore rise **above 20 %** while it waits; the 20 % cap describes the *target* reserve of the dial allocation, not a ceiling that forces parked money into the overflow sleeve. Proceeds from unwinds/trims go to XEON the same way. Only a buy signal moves parked money.
* **Powder zones** (powder = XEON + overflow, share of NAV; U = 100 % − I): floor = max(5 %, U − 15 pp).

| Powder | Allowed |
|---|---|
| ≥ floor | all rules active |
| < floor (red) | only T1/T2 at **half size**; no dial deployments; no T3 |
| exhausted | no purchases |

## 6a. Monthly contributions
* **SEK 10,000 per month** (adjustable only by changelog), on the **first trading day of each month** at the close; the first one is the first monthly date after launch. Launch capital **SEK 1,000,000** is separate.
* **v2.2 – parked until a buy signal:** every contribution goes into **XEON** and stays there (uninvested in risk assets) until one of these **buy signals** fires:
  1. a **drop tranche** (§4) – including tranches already crossed on launch day;
  2. the **regional dial rising** (§5.4) by 5 pp or more;
  3. a **VIX fear tranche** (§4a);
  4. a **rebalancing** (§7): if a basket member is underweight beyond its band and no winner's proceeds cover it, it is topped up from XEON *above* its target (parked contributions) – otherwise rebalancing stays internal.
  Each signal buys only its own defined amount; parked money is never deployed just because it is there or because a monthly date arrived. The benchmark receives the **identical amount on the identical date** (`benchmark.md`). Flows are logged in `ledger/cash_flows.csv`.

## 7. Rebalancing – harvest volatility between volatile, weakly-correlated assets
* **Basket (4 members):** **Bitcoin** (BTCW), **Gold** (SGLD), **EM** (EIMI + NDIA), **AI infrastructure** (VVSM + GRID + VPN + NUKL). Targets = the dial-scaled targets of §3.
* **Calendar:** first trading day of Jan / Apr / Jul / Oct. Rebalancing is funded **only from winners' proceeds** (no sales elsewhere to fund buys). Any member whose weight (tranche and fear units excluded) is more than **10 %** (relative) above its target is sold down to target; any member more than **10 %** below target is topped up **only from those proceeds**, pro rata to the shortfall, within caps. Leftovers go to XEON.
* **Band (monthly check):** same action, but only when a member is more than **30 %** (relative) away from its target.
* The top-up of a laggard from a winner's proceeds is internal. **v2.2:** if a laggard is still short after the winners' proceeds, it may be topped up from XEON above its target (parked contributions) – rebalancing counts as a buy signal. The overflow sleeve is not sold for rebalancing.
* **Evidence (real data, `portfolios/open-portfolio/data/correlation_1y.csv`, daily SEK returns, 252 days to 2026-12-08):** BTC–gold **0.33**, BTC–EIMI 0.42, BTC–VVSM 0.38, gold–EIMI 0.43, gold–VVSM 0.31, NDIA–VVSM 0.16 – so the premise holds for Bitcoin, gold and India. **But EIMI–VVSM is 0.86** (EM index heavy in the same chip names), so rebalancing between "EM" and "AI" harvests much less than the label suggests; the rule stays (it is simple), the expectation is lowered. Weekly (5-day) correlations are lower still (BTC–gold 0.17).
* Other positions: monthly check, trim only via §8.

## 8. Taking profits
a. **Trim rule (generic):** if a position's weight (tranche and fear units excluded) is above **1.5 × its target** at the monthly check, sell down to **1.25 × target**; proceeds to the reserve.
b. **Tranche unwind:** units bought through tranches (§4) are sold at the next close when the drawdown has recovered to ≤ 0.25 × trigger; proceeds to the reserve. Re-arms the levels.
c. **Hard cap breach:** trim to the cap at the next close (position, theme, group).
d. **AI infrastructure – explicit profit-taking:** at the monthly check, if the whole AI theme (VVSM + GRID + VPN + NUKL, ex tranche/fear units) is above **1.35 × its dial-scaled target** (today 13.0 % of NAV → trim line 17.55 %), sell all four pro rata down to **1.15 ×** (14.95 %). Theme cap 32 % applies on top. New AI money comes only from the dial, contributions and drop tranches (vol-scaled triggers: VVSM 30 %, GRID 19.3 %, VPN 19.2 %, NUKL 29.8 %).
e. No profit-taking on core holdings except via (a), (c) and the §7 calendar.

## 9. Thesis checks and the exit rule
Each satellite has a falsification test in `theses/`; run quarterly and published. **Test failed →** "under review": no new buys (no tranches, deployments or contribution money); within 30 days a dated changelog entry decides keep / halve / exit; proceeds to the reserve. A price drop alone is **not** a failed thesis – a failed *thesis* is its own evidence turning (see each file).

## 10. Review cadence
| When | What |
|---|---|
| Daily (after Xetra close) | Prices, VIX and snapshot; cap/trigger/fear checks; signals for next close |
| Weekly | Public snapshot vs benchmark |
| Monthly (first trading day) | Dial (§5), contribution (§6a), trims (§8), band check (§7) |
| Quarterly (first trading day of Jan/Apr/Jul/Oct) | Refresh vols and triggers, calendar rebalance (§7), thesis tests, regional valuation refresh, regime-coverage note (informational) |
| Yearly | Full rulebook review; changes only via changelog, never retroactive |

**Regime-coverage check (informational only).** Each quarter we list which holdings are expected to hold up in each of four regimes (growth up/down × inflation up/down). It never triggers a trade.

## 11. Paper-trading assumptions
* Fills at the closing price of the execution day; **0.10 % notional cost per trade in risk instruments** (XEON legs free); the benchmark is charged 0.10 % on every purchase too.
* Fractional units allowed. Listing-currency prices are converted to SEK at the same-date FX (Yahoo `EURSEK=X`, `USDSEK=X`); rate and source are stored per trade.
* TERs are inside prices; no taxes; all holdings accumulate (or pay no dividend); XEON accrues in its price.

## 12. What the portfolio does *not* do
No forecasts, leverage, shorting, options, stock picking, news trading or discretionary overrides: if the rule says nothing, nothing happens. Every trade names its rule (`ledger-schema.md`).

## 13. Changes, changelog and history
Public git repository; every change is a commit. A rule change needs a changelog entry (date, version, what, why, who proposed, effective date). Trades and snapshots are append-only; corrections are new rows. Exceptions to the yearly cycle: a data/ISIN error, instrument closure/merger, or a regulatory requirement – each with a dated entry.

## 14. Where the ideas come from
Details and sources: `strategy.md`, "Inspiration".

| Idea | From | Where |
|---|---|---|
| Be bold when others are fearful, never forecast timing | Buffett, Templeton, Marks | §4, §4a, §6, §12 |
| Balance across environments | Dalio (All Weather) | §3 mix, §7, §10 regime check |
| Equity bias, low cost, disciplined rebalancing | Swensen | §3 (TER), §7 |
| Barbell: safe reserve + capped bold bets | Taleb | §3 caps, §6 floor, §8c |
| Test the thesis, cut mistakes | Soros, Druckenmiller | §9; §4 trend filter **variant B** (v2.2; v2.1 had removed the filter entirely) |
| Valuation says something about long-horizon returns | Shiller (CAPE), Research Affiliates | §5 per-region dial |

**Deliberately not borrowed:** leverage, long-bond ballast, illiquid private assets, options/tail hedges, shorting, concentrated macro bets, single-stock picking.

## 15. Worked examples (real data, closes of 2026-12-08)
* **Copper miners (COPX / 4COP.DE):** 52-week high ≈ €65.0, 1y vol 46.6 % vs benchmark 13.6 % → ratio 3.43 → 34 % → capped at **30 %**. T1 price ≈ **€45.49**; last close €45.455 → T1 fires: 15 % × target 3.0 % of NAV = **0.45 % of NAV = SEK 4,500** (bought on launch day at the close).
* **AI trim:** AI theme target today 13.0 % of NAV. If the four AI funds together reach 18 % of NAV (> 17.55 %), sell pro rata back to 14.95 %: ≈ 3.05 % of NAV goes to XEON.
* **Fear tranche:** VIX closes at 36 → F1 and F2 fire: +15 % of each equity-like target (e.g. CSPX 7.0 % → +1.05 % of NAV), at the next close.

## 16. Crash playbook
Pre-written, public: `crash-playbook.md` (what is bought at benchmark −20 / −30 / −40 %).
