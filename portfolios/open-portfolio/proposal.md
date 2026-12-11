# Proposal – starting capital, day-one allocation, site, names

*Draft v2.2 (2026-12-10). Fictional (paper-money) portfolio. Nothing has been traded, created or published. **Approved by Sebastian on 2026-12-10:** SEK 1,000,000 start; SEK 10,000 per month; dial 50–95 %; already-crossed tranches applied on launch day; Bitcoin 8 %; name Open Portfolio (openportfolio.se); disclosure Version B. Still open: see §6.*

## 1. Starting capital and base currency (approved)

**SEK 1,000,000 (paper), base currency SEK**, plus **SEK 10,000 on the first trading day of each month** (adjustable only via a dated changelog entry). At EUR/SEK 11.2573 (Yahoo, 2026-12-10) SEK 1,000,000 ≈ EUR 88,800. Cost assumption: 0.10 % notional per risk-instrument trade, the same on every benchmark purchase. The SEK/EUR/USD discussion from the first draft is unchanged: FX noise affects absolute SEK returns but cancels in the comparison with the (EUR-listed) benchmark.

## 2. Day-one allocation (v2.2 rulebook)

**Rule:** targets = strategy weight × the region's dial (rulebook §5); unallocated share → XEON (max 20 %) + overflow into the cheapest regions (§6); then tranches that are already crossed are bought at the launch close, funded from XEON first; overflow is sold only for a shortfall. Dial readings per region (`valuation.md`, fetched 2026-12-10): US 50 %, Europe 50 %, Japan **70 %**, EM 50 %, India 50 %, all-country 50 % → **invested share I = 60.2 %**, unallocated 39.8 % = XEON 20 % + overflow 19.8 %.

**Preview with the 2026-12-08 closes (recomputed on the actual launch day; `python engine/cli.py dayone`).** There is **one** allocation: launch day is fully deployed to the dial-scaled targets, plus the already-crossed drop tranches (bought at the launch close, funded from XEON first; overflow is sold only for a shortfall). **v2.2 (trend-filter variant B):** T1 always buys; an already-crossed T2/T3 whose price is below its 200-day average waits. Today that is the **Bitcoin T2 (≈ SEK 16,000)**: BTCW is SEK 91,901 (9.2 %) instead of 107,874 (10.8 %). The ≈ SEK 16,000 is not left in XEON: on launch day the overflow sleeve (small-cap value) is filled from XEON above its target and takes it up (ZPRV +6,854, AVWS +4,558, ZPRX +4,558). The Bitcoin T2 is bought at the first close on which BTCW is above its 200-day average (funded XEON first, then overflow). Risk assets ≈ **80 %** of NAV; XEON ≈ 20 %.

| Instrument | Role | Strategy weight | Target (NAV) | Cap | Day-one SEK | Day-one % of NAV |
|---|---|---|---|---|---|---|
| iShares Core S&P 500 USD (CSPX) | Core: US large cap | 14 % | 7.00 % | 25 % | 69,930 | 7.0 % |
| iShares Nasdaq 100 (CNDX) | Core: US growth tilt | 6 % | 3.00 % | 12 % | 29,970 | 3.0 % |
| iShares Core MSCI Europe EUR (EUNK) | Core: Europe | 7 % | 3.50 % | 12 % | 34,965 | 3.5 % |
| iShares Core MSCI Japan IMI (IJPA) | Core: Japan | 6 % | 4.20 % | 10 % | 41,958 | 4.2 % |
| iShares Core MSCI Emerging Markets IMI (EIMI) | Core: emerging markets | 6 % | 3.00 % | 11 % | 29,970 | 3.0 % |
| iShares MSCI India USD (NDIA) | Emerging growth: India | 5 % | 2.50 % | 9 % | 24,975 | 2.5 % |
| VanEck Semiconductor (VVSM) | AI infrastructure | 13 % | 6.50 % | 20 % | 74,669 | 7.47 % |
| First Trust Nasdaq Clean Edge Smart Grid Infrastructure Acc (GRID) | AI infrastructure | 6 % | 3.00 % | 10 % | 29,970 | 3.0 % |
| Global X Data Center REITs & Digital Infrastructure USD Acc (VPN) | AI infrastructure | 3 % | 1.50 % | 6 % | 17,231 | 1.72 % |
| VanEck Uranium and Nuclear Technologies A (NUKL) | AI infrastructure | 4 % | 2.00 % | 8 % | 22,975 | 2.3 % |
| Global X Copper Miners USD Accumulating (COPX) | Energy-transition materials | 6 % | 3.00 % | 10 % | 34,463 | 3.45 % |
| iShares Healthcare Innovation (HEAL) | Longevity & healthcare innovation | 6 % | 3.00 % | 10 % | 29,970 | 3.0 % |
| WisdomTree Physical Bitcoin (BTCW) | Bitcoin | 8 % | 8.00 % | 12 % | 91,901 | 9.2 % |
| Invesco Physical Gold ETC (SGLD) | Gold | 10 % | 10.00 % | 15 % | 114,876 | 11.5 % |
| State Street SPDR MSCI USA Small Cap Value Weighted (ZPRV) | Overflow: US small-cap value | 0 % | 8.50 % | 10 % | 65,019 | 6.51 % |
| Avantis Global Small Cap Value USD Acc (AVWS) | Overflow: global small-cap value | 0 % | 5.65 % | 12 % | 43,244 | 4.33 % |
| State Street SPDR MSCI Europe Small Cap Value Weighted (ZPRX) | Overflow: Europe small-cap value | 0 % | 5.65 % | 8 % | 43,244 | 4.33 % |
| Xtrackers II EUR Overnight Rate Swap 1C (XEON) | Cash / short-term reserve | 0 % | 20 % (target) | 20 % | 199,870 | 20.0 % |
| **Total (after 0.10 % costs)** | | 100 % | | | **999,200** | 100 % |

**AI infrastructure sizing (largest satellite):** strategy weight 26 % → target **13.0 % of NAV** today (VVSM 6.5, GRID 3.0, VPN 1.5, NUKL 2.0), cap 32 %, trim line 17.55 %. Day-one SEK **144,845** (incl. T1 on VVSM, VPN, NUKL).

Honest points:
* Bitcoin (−52 %), uranium fund NUKL (−41 %), semiconductors (−34 %), copper (−30 %), gold (−23 %) and the data-centre fund VPN (−25 %) all start after big falls from their 52-week highs; that is what the drop rule is built for, and they can keep falling.
* The 12-month hindsight (`strategy.md` §5) trails the benchmark for every version. The 2× goal is not something the numbers support yet.

## 2a-0. Trend-filter decision (v2.2, adopted 2026-12-10)
Sebastian delegated the choice ("change in the best way, not based on just this year"). **Variant B is official:** T1 always buys; T2/T3 and the VIX fear tranche require the price above its 200-day average, otherwise they wait; monthly contributions park in XEON until a buy signal. Basis: the multi-decade robustness test and scenario reasoning (`longrun-trend-test.md`, `strategy.md` §5b); the evidence for B over no filter is weak, the evidence against the all-buys filter (C) is clear. Launch-day effect: see the day-one table (Bitcoin T2 ≈ SEK 16,000 waits).

## 2a. Monthly contributions
SEK 10,000 on the first trading day of each month. **v2.1:** it always goes into **XEON** first and is deployed only when a buy signal fires (drop tranche, regional dial rising, VIX fear tranche, rebalancing). The benchmark receives the identical amount on the identical date. TWR and XIRR are reported against the benchmark.

## 3. Planned site structure (Astro on Cloudflare Pages)

**Principles:** static site, content in git (Markdown + CSV), no accounts, no cookies needed, free tier hosting. The disclaimer banner is in the *layout* so it appears on every page; "prices as of" and "text updated" timestamps are part of the layout too.

| Page | Content |
|---|---|
| `/` Dashboard | NAV in SEK, since-launch return vs MSCI ACWI (line chart, same dates), excess return, reserve level gauge, latest 5 trades, status of each theme |
| `/allocation` | Current vs target weights (donut + table), caps, reserve zone, drawdown-from-high per holding with trigger levels |
| `/trades` | Every trade with date, instrument, side, size, price, FX, **rule ID and plain-language reason**, link to thesis; filter by instrument/rule; CSV download |
| `/performance` | Cumulative/annualised return, excess vs benchmark, max drawdown, volatility, weekly table; methodology link |
| `/crash-playbook` | The pre-written crash playbook (`crash-playbook.md`, regenerated quarterly) |
| `/valuation` | Per-region CAPE readings, sources and fetch times (`valuation.md`) |
| `/themes` and `/themes/[slug]` | The themes (AI infrastructure, energy-transition materials, longevity, Bitcoin, gold, India, overflow/value regions): thesis, falsification test, latest quarterly check result, sizing, instrument |
| `/rulebook` | Rendered rulebook with version, effective date and diff link |
| `/changelog` | Append-only entries (rendered from `ledger/changelog.md`), RSS feed |
| `/universe` | Table of instruments: ISIN, ticker, exchange, currency, TER, weights |
| `/methodology` | Benchmark, volatility/triggers (the current `volatility.md`), data sources and data-quality notes |
| `/disclaimer`, `/about` | Full disclaimer (SV/EN toggle), author identity, contact, AI disclosure |

**Data pipeline:** GitHub Actions (scheduled, ~18:15 Europe/Stockholm on trading days) → fetch prices → rules engine evaluates caps/triggers → appends rows to `ledger/*.csv` → commits → Cloudflare Pages rebuilds. Quarterly: refresh volatilities (`engine/fetch_vol.py`). The rules engine is small, deterministic and unit-tested (the worked example in the rulebook is a test case). SV/EN language switch from day one is recommended because of the Swedish audience.

Build effort (rough): rules engine + data pipeline: the larger half; Astro site: straightforward. Not started – waiting for approval.

## 4. Repository name options (nothing created)

`gh repo list sgedda` was run on 2026-12-10 (gh is authenticated as `sgedda`; 26 repos). **No related repo exists.** Nearest names: `Open-Accounting` (public) and `marketanalyser` (public) – neither is related by name; I did not open them.

1. **`open-portfolio`** (recommended)
2. `glass-portfolio` (transparent, rules and trades visible to all)
3. `dip-ledger` (emphasises the buy-the-drop rule and the append-only ledger)

## 5. Project name ideas with domains

Availability was checked only with a public RDAP lookup (rdap.org) plus a DNS NS lookup on 2026-12-10 – **not authoritative; confirm at a registrar before relying on it. Trademarks were not checked. Nothing was bought.**

| Name | Idea | Domain candidates | Result |
|---|---|---|---|
| **Open Portfolio** (recommended, matches the brief) | Open book: all rules, trades and changes public | `openportfolio.se`, `openportfolio.nu` | `.se` and `.nu`: no registration/DNS found → look available. `openportfolio.com`, `.org`, `.dev`, `.ai`: registered (RDAP record exists); `.io`: has name servers → registered |
| **Glass Portfolio** (SV: *Glasportföljen*) | Glass-house transparency | `glassportfolio.com`, `glassportfolio.org`, `glassportfolio.se`, `glasportfoljen.se`, `glasportfolj.se` | all five: no registration/DNS found → look available |
| **Dip Ledger** | The buy-the-dip rule + the immutable ledger | `dipledger.com`, `dipledger.org`, `dipledger.se`, `dipledger.io` | all four: no registration/DNS found → look available (`.io` RDAP coverage is weak; DNS-only evidence) |

My pick: **Open Portfolio on `openportfolio.se`** (plus optionally `.nu`). The .com/.org are taken, so the brand would be Swedish-first; if an international brand matters, **Glass Portfolio** has the cleaner .com/.org.

## 6. Decisions

**Approved by Sebastian (2026-12-10):** capital SEK 1,000,000 and SEK 10,000/month; project name Open Portfolio on `openportfolio.se` (nothing registered or created yet); dial 50–95 %; already-crossed tranches on launch day; Bitcoin sleeve 8 %; disclosure Version B (he may hold similar instruments – `compliance.md` §4); **remove the 200-day trend filter entirely; monthly contributions parked in XEON until a buy signal; launch day = fully deployed allocation.**

**Still open (small):**
1. **Author identity on the site** (name/title) and a contact email (compliance §1/§2).
2. **Data licensing:** Portfolio Lab/Research Affiliates, Shiller and Yahoo readings are published as derived numbers only; confirm acceptable before launch.
3. **Lawyer read** of the disclaimer, the Bitcoin-ETP/MiCA wording and the MAR/FI references (recommended).
4. **License of this template:** suggested MIT (code) and CC BY 4.0 (content) – see `../../LICENSE*`.
5. Registering the domain and creating the repo – only when he says so.
