# Open Portfolio – Rulebook v1.0 (DRAFT for approval)

> **Drafting note (2026-12-10, pre-launch):** this is still pre-launch v1 drafting. Sebastian's new requirements of 2026-12-10 were added: (1) a valuation-based "invested-share dial" with a **minimum of 50 % invested**, (2) **monthly contributions of SEK 10,000**, (3) time-weighted and money-weighted return reporting. No public changelog entry is needed yet (see `ledger/changelog.md`, drafting note).

> **Fictional, educational.** Open Portfolio is a *paper-money* portfolio run by an AI on behalf of Sebastian Gedda. No real money is invested and nothing here is investment advice. See `compliance.md` for the disclaimer shown on every page.
>
> Rules change **only** through dated entries in the public changelog, each with a reason. History is never rewritten (§13).

---

## 1. Goal and how we keep score

* **Goal:** beat the MSCI ACWI (measured with the iShares MSCI ACWI UCITS ETF, see `benchmark.md`) by a wide margin – we *aim* for roughly **2× the benchmark's return over a full market cycle**.
* **"Full cycle"** = at least 5 years *and* at least one benchmark drawdown of 20 % or more followed by recovery to a new high.
* **Scoreboard (both the portfolio and the benchmark, with identical monthly contributions on identical dates):**
  * **Time-weighted return (TWR):** removes the effect of contributions; it measures the *strategy*. Computed daily by chaining sub-period returns: r_t = V_t ÷ (V_(t−1) + CF_t) − 1, where V is the end-of-day value and CF_t is a contribution on day t (0 otherwise); TWR = Π(1 + r_t) − 1. Contributions are treated as arriving at the end of the day, at the same close used for the fill. Annualised TWR = (1 + TWR)^(365 ÷ days) − 1.
  * **Money-weighted return (XIRR):** includes the timing and size of contributions; it measures the *investor's* experience. It is the annual rate r solving Σ CF_i ÷ (1 + r)^(days_i ÷ 365) = 0, with the starting capital and each contribution as negative flows and the current value as a positive flow on the valuation date.
  * Also shown: cumulative return on money invested (value ÷ total contributed − 1), excess return in percentage points (TWR basis and XIRR basis), and return multiple (only while the benchmark return is positive).
  * With identical contributions on both sides, TWR and XIRR are compared like for like. Measured since launch, same dates, same costs, same FX (see `benchmark.md`).
  * **Dial caveat:** the dial deliberately holds part of the portfolio in the reserve, so when markets rise the portfolio will lag a fully invested benchmark. This is a stated trade-off, not an accident.
* **Honest expectation:** 2× without leverage, shorting or options is *very* ambitious. This portfolio may trail the benchmark for years; that is a legitimate and publishable outcome. Early on, 1 year of data means nothing.

## 2. What may – and may not – be held

**Allowed:** liquid, exchange-traded UCITS ETFs, plus physically backed ETCs/ETPs for gold and Bitcoin, listed on Xetra, London, Euronext, Nasdaq Stockholm or SIX. Long only.

**Never allowed:** leverage or leveraged/inverse products, short positions, options/futures, single stocks, unlisted or illiquid instruments, structured notes, and instruments whose provider could not be named and checked. No borrowing: cash can never go below zero.

Liquidity test for a new instrument: fund size ≥ EUR 250 m *and* a listing on at least one major exchange with daily volume. Anything failing the test needs a changelog entry that explains why it is still acceptable.

## 3. Structure and target weights

| Role | Instrument | Ticker | Target | Cap |
|---|---|---|---|---|
| Core | iShares Core MSCI World | IWDA / EUNL | 20 % | 32 % |
| Core | iShares Nasdaq 100 | CNDX / SXRV | 10 % | 16 % |
| Core | iShares Core MSCI EM IMI | EIMI / IS3N | 8 % | 13 % |
| Satellite – AI infrastructure | VanEck Semiconductor | VVSM | 12 % | 19 % |
| Satellite – Energy-transition materials | Global X Copper Miners | COPX / 4COP | 5 % | 8 % |
| Satellite – Energy-transition materials | VanEck Rare Earth & Strategic Metals | REMX / VVMX | 4 % | 6 % |
| Satellite – Longevity & healthcare innovation | iShares Healthcare Innovation | HEAL / 2B78 | 7 % | 11 % |
| Satellite – Bitcoin | WisdomTree Physical Bitcoin | BTCW | 8 % | 12 % |
| Satellite – Gold | Invesco Physical Gold ETC | SGLD / 8PSG | 7 % | 11 % |
| Satellite – Emerging growth (India) | iShares MSCI India | NDIA / QDV5 | 7 % | 11 % |
| Reserve | Xtrackers II EUR Overnight Rate Swap (cash-like) | XEON | 12 % (= 100 % − 88 %) | dial-dependent (§5) |
| **Total** | | | **100 %** | |

**Two layers of weights (important):**
* **Strategy mix (the table above):** how the *invested* part is split between instruments. Core + satellites = **88 %** of NAV when fully invested; the mix is fixed: core 43.2 % and satellites 56.8 % *of the invested part*.
* **Invested share (the dial, §5):** how much of the portfolio is invested at all. It ranges from **50 % to 95 %**. The rest is the reserve. Target weight of an instrument = strategy-mix weight × invested-share target ÷ 88 %. *Example:* dial 50 % → IWDA target = 20 % × 50/88 = 11.36 % of NAV.

Full details (ISIN, exchange, currency, TER): `universe.csv`. Why each satellite: `theses/`.

### Caps (checked every trading day)
* **Per position:** the "Cap" column above (≈ 1.6 × target). A position above its cap is trimmed back to its cap at the next fill.
* **Per theme (all positions in the theme together):** AI infrastructure 19 %; Energy-transition materials 12 %; Longevity 11 %; Bitcoin 12 %; Gold 11 %; India/emerging growth 11 % (India + the EM core fund together max 22 %).
* **Group caps:** all satellites together ≤ 60 %; Bitcoin + gold together ≤ 20 %; US-listed tech exposure (CNDX + VVSM together) ≤ 32 %.
* **Reserve:** bounds follow the dial (§5–§6). Hard ceiling 50 % (= minimum 50 % invested).
* The per-position caps above are absolute (share of NAV). At a low dial the scaled targets are much smaller than the caps, so the caps only bind after strong outperformance.

## 4. The drop-buying rule ("buy big drops, but in steps")

**Reference high.** For every held instrument except the reserve: the highest *daily closing price* in the last **52 weeks (252 trading days)** on its listing in the listing currency (Xetra EUR; Bitcoin ETP: London USD).

**Drawdown.** `drawdown = 1 − close ÷ 52-week high`.

**Trigger (the size of drop that counts as "big" for that instrument):**

> **trigger = clamp( base drop × (instrument 1-year volatility ÷ benchmark 1-year volatility), floor, cap )**
> with **base drop = 10 %, floor = 8 %, cap = 30 %**.

* *Volatility* = standard deviation of daily log returns over the last 1 year, ×√252 (annualised), from real closing prices. Benchmark = the ACWI ETF on Xetra.
* Intuition: if the world index normally swings 13 %/year, a 10 % fall is notable. A Bitcoin ETP that normally swings 43 %/year needs a much bigger fall before it counts as "unusual".
* **Refresh:** volatilities and triggers are recalculated on the first trading day of each quarter and then **frozen** until the next refresh – so a crash cannot move the goalposts mid-fall. Current values: `volatility.md`.

**Tranches (never all at once).** Each instrument has three buy levels:

| Level | Fires when drawdown ≥ | Buy size (share of the instrument's *dial-scaled target weight*, taken from the reserve) |
|---|---|---|
| T1 | 1.0 × trigger | +15 % of target |
| T2 | 1.5 × trigger | +20 % of target |
| T3 | 2.0 × trigger | +25 % of target |

Total possible extra per instrument = +60 % of its dial-scaled target weight (the strategy-mix targets in §3; at today's dial of 50 % the scaled targets are 50/88 of them).

*Example (VanEck Semiconductor, target 12 %, trigger 30 % on today's data):* T1 at −30 % buys 1.8 % of the portfolio, T2 at −45 % buys 2.4 %, T3 at −60 % buys 3.0 %.

**Execution details**
* Signal is checked once per trading day after the Xetra close; the paper fill is at the **next trading day's close** (so we never trade on a price we could not have acted on).
* A tranche fires **once per cycle**. It re-arms only after it has been unwound (§8b), i.e. once the drawdown is back to 0.25 × trigger or less.
* If the reserve cannot pay (see §6 zones), the tranche is skipped, not postponed; it may fire later only if the level is crossed again.
* Core instruments follow the same rule (their triggers are smaller because their volatility is lower).
* Reserve instrument has no trigger.
* **Interaction with the dial:** a tranche is allowed to push the invested share *above* the dial target (up to 100 % in an extreme case) – that is intentional: after a big fall we want to buy. The dial re-applies at the next monthly evaluation (§5.5) and never forces sales itself.

## 5. The invested-share dial ("invest as much as we value the market", minimum 50 %)

**Idea.** When the stock market is expensive we keep more in reserve; when it is cheap, or after a big fall, we are nearly fully invested. Whatever happens, **at least 50 % stays invested**. This is a slow, valuation-based dial, *not* market timing on short-term forecasts.

### 5.1 The valuation input (real, free, repeatable)
* **Source:** Robert Shiller's data file *"US Stock Price, Earnings and Dividends as well as Interest Rates and CAPE since 1871"* (site **shillerdata.com**, file `ie_data.xls`, updated by Shiller; monthly from 1871). Script: `engine/fetch_cape.py`.
* **Measure:** **CAPE** (cyclically adjusted price/earnings: price ÷ average inflation-adjusted earnings of the last 10 years) for the **US** stock market (S&P Composite).
* **Percentile:** where the latest CAPE stands compared with the **trailing 30 years** (360 months) of CAPE, in percent. Using a trailing window avoids judging today by 19th-century norms and avoids using data from the future. Full history since 1881 would put today's CAPE at the 98th percentile; the 30-year window gives ~90 %.
* **Lag rule:** we use the latest **completed** month; the current month's row in Shiller's file is partial (the file says so itself). Conservative: the value for month M is treated as known from the first day of month M+2.
* **Limitation – US only:** there is no free, redistributable long-history *global* CAPE series we found (MSCI's global valuation data are licensed; free pages show only the latest value). The US is ~60–65 % of MSCI ACWI, so it is a reasonable but imperfect proxy. Global valuation is a "watch item" (§5.6).
* **Licensing:** Shiller publishes the file for free download for use alongside his book; the file carries no explicit licence. We publish the **derived** dial reading (percentile, band, invested-share target) and cite the source; we do not republish the raw file. Check before launch.

### 5.2 The mapping
| CAPE percentile (trailing 30 y) | Market is… | Base invested share |
|---|---|---|
| below 20 % | cheap | **95 %** |
| 20 – 40 % | below average | **85 %** |
| 40 – 60 % | average | **70 %** |
| 60 – 80 % | above average | **60 %** |
| 80 % and above | expensive | **50 %** |

**Drawdown boost** – add if the benchmark (ACWI ETF) is below its 52-week closing high by:

| Benchmark drawdown ≥ | Add to invested share |
|---|---|
| 10 % | +5 pp |
| 20 % | +10 pp |
| 30 % | +15 pp |

**Dial target = clamp(base + boost, 50 %, 95 %).** Reserve target = 100 % − dial target (5 % to 50 %). The 5 % minimum reserve keeps some powder for drop-buying even in a cheap market.

### 5.3 Today's reading (real data; details in `valuation.md`)
CAPE for **November 2026 = 38.37**; trailing-30-year percentile = **89.7 %** → base **50 %**. Benchmark drawdown from its 52-week high = **4.3 %** → boost 0. **Dial = 50 % invested, reserve target 50 %.** (Shiller file fetched 2026-12-10 09:02 Europe/Stockholm.)

### 5.4 How often and when it acts
* **Evaluated monthly**, on the **first trading day of the month** (same day as the monthly contribution, §6a), using the latest completed CAPE month and the benchmark drawdown at the previous close.
* **Asymmetric – dial up and dial down are different:**
  * **Dial target above the actual invested share** (market cheaper / big fall): we deploy from the reserve to close the gap. Deployment order: (1) any unfilled drop-tranche budget of instruments below their trigger levels (§4); (2) the remaining gap goes to all invested instruments in proportion to their strategy-mix weights, **trend filter:** satellites receive money only if they close above their 200-day average – money for satellites that fail the filter goes to the core instruments (IWDA first), never above caps. If the reserve cannot fund it, we stop at the reserve floor.
  * **Dial target below the actual invested share** (market more expensive): **no selling.** The invested share drifts down only through profit-taking/tranche unwinds (§8) and through new contributions (§6a), which then go to the reserve.
* The dial changes in steps of 5–15 pp per band; to avoid churn, a change is acted on only if it moves the target by **5 pp or more** from the last applied target.

### 5.5 Interaction with the other rules (summary)
| Rule | Interaction |
|---|---|
| Drop triggers (§4) | Fire independently, funded by the reserve, may push invested above the dial target. |
| Reserve bounds (§6) | Reserve target = 100 % − dial; floor = max(5 %, 100 % − dial − 15 pp); ceiling 50 % (= minimum 50 % invested). |
| Caps (§3) | Absolute; a tranche or deployment stops at the cap. |
| Rebalancing (§7) | Bands are relative to the **dial-scaled** target weights. |
| Contributions (§6a) | Fill the gap to the dial target first; surplus to the reserve. |

### 5.6 Watch items
Free global valuation series, earnings yield vs real yields (real 10-year yield is in Shiller's file too), and valuation for EM/India. None is used in v1.

## 6. The reserve (cash / short-term "dry powder")

* **Instrument:** XEON (overnight euro rate) plus any small cash residue in the base currency. Paper cash earns nothing; XEON earns the fund's published return.
* **Bounds follow the dial:** reserve target **R = 100 % − dial**; **floor = max(5 %, R − 15 pp)**; **ceiling 50 %** (because at least 50 % must be invested). *Today (dial 50 %): R = 50 %, floor 35 %, ceiling 50 %.*
* **Zones** (relative to R)

| Reserve level (share of NAV) | What is allowed |
|---|---|
| ≥ R (green) | all rules active |
| between floor and R (amber) | drop tranches at full size; dial deployments allowed |
| below floor (red) | only T1 and T2 tranches, at **half size**; no dial deployments |
| reserve exhausted | no purchases |

* **Refilling:** money from profit-taking and tranche unwinding (§8) and monthly contributions (§6a) go to the reserve first, until it is back at R.
* **Ceiling:** if the reserve exceeds 50 %, the excess is invested at the next close in the most underweight core instrument (never above its cap). In practice this only happens through large contributions while the dial is at 50 %.

## 6a. Monthly contributions

* **Amount:** **SEK 10,000 per month.** Adjustable only by a dated changelog entry (with a reason); the new amount applies from the next contribution date.
* **Day:** the **first trading day of each month** (Xetra calendar), recorded at the close. The first contribution is on the first monthly date after launch. Launch capital (SEK 1,000,000) is separate.
* **Where it goes:**
  1. Compute the gap = dial target × (NAV after the contribution) − current invested value.
  2. If the gap is positive, the contribution fills it (split as in §5.4 step 2, with the trend filter for satellites); anything left over goes to the reserve.
  3. If the gap is zero or negative, the whole contribution goes to the reserve.
* **Benchmark:** receives the **identical contribution on the identical date**, fully invested in the benchmark ETF at the same close (see `benchmark.md`).
* Cash flows are logged in `ledger/cash_flows.csv` (see `ledger-schema.md`).

## 7. Rebalancing

* **Check:** monthly (first trading day, together with the dial and the contribution) and always after a rule trigger.
* **Bands (relative to the dial-scaled target weight):** core ±20 %; satellites ±30 %; reserve per §6. *Example:* dial 50 % → IWDA dial-scaled target 11.36 % → band 9.1 %–13.6 %.
* **Over the band →** trim back to target (this is the profit-taking in §8a). **Under the band →** do nothing by itself (drops are handled by §4 – we do not "average down" outside the tranche rules).
* Rebalancing sells only what is *above* band/cap; it never sells an underweight holding to fund another one, except for a thesis exit (§9). *Reason:* keeps the rule set simple and avoids churn.
* Realistic frictions: see §11.

## 8. Taking profits

a. **Trim rule:** if a position's weight is above **1.5 × target** (or above the upper rebalancing band at the monthly check), sell down to **1.25 × target**; proceeds to the reserve (§6).
b. **Tranche unwind:** units bought through tranches (§4) are sold again when the drawdown has recovered to **0.25 × trigger or less** (i.e. the position is back near its high). The position returns to its normal weight; proceeds to the reserve. *Idea: we rent the "fear discount", we do not marry it.*
c. **Hard cap breach:** trim to cap immediately (next close).
d. No profit-taking on core holdings except via (a)–(c).

## 9. Thesis checks and the exit rule

Each satellite has a *falsification test* in `theses/`. At each quarterly review the test is run and published.
* **Test failed →** the satellite is flagged **"under review"**: no new buys (no tranches, no dial deployments, no contribution money). Within 30 days, a dated changelog entry decides: keep (with the reason), halve, or exit. Exit proceeds go to the reserve.
* A big price drop alone is **not** a failed thesis – it is the situation the tranche rule was written for. A failed *thesis* is the thesis's own evidence turning (see each file).

## 10. Review cadence

| When | What |
|---|---|
| Daily (after Xetra close) | Prices fetched, snapshot written, cap/trigger checks, signals queued for next close |
| Weekly (Friday) | Public weekly snapshot with benchmark comparison |
| Monthly (first trading day) | Dial evaluation (§5), monthly contribution (§6a), rebalancing band check |
| Quarterly (first trading day of Jan/Apr/Jul/Oct) | Refresh volatilities and triggers, thesis falsification tests, reserve ceiling check, data-quality report, **regime-coverage check** (below) and a short "where are we in the cycle" note (information only – never changes weights) |
| Yearly | Full rulebook review. Changes only via changelog, effective the next trading day, **never retroactive** |

**Regime-coverage check (Dalio-inspired, informational only).** Each quarter we list which holdings are expected to hold up in each of the four environments – growth rising/falling × inflation rising/falling – and publish the table. If a regime has *no* satellite expected to help, we write that down and consider it at the yearly review. It never triggers a trade by itself.

## 11. Paper-trading assumptions (stated so the numbers are credible)
* Fills at the closing price of the execution day; each trade is charged a notional **0.10 %** cost (commission + spread); the benchmark is charged the same on its purchase at launch and on each monthly contribution purchase (like for like).
* Fractional units are allowed (paper). Prices are in listing currency and converted to the base currency at the same-timestamp FX rate; the rate and its source are stored on every trade.
* TERs are already inside fund prices; no separate fee. No taxes modelled.
* Dividends: all holdings are accumulating (or pay no dividend), so nothing to book. XEON accrues in its price.

## 12. What the portfolio does *not* do
No market timing based on forecasts, no leverage, no shorting, no options, no stock picking, no trading on news, no discretionary overrides: if the rule says nothing, nothing happens. Every trade names the rule that triggered it (`ledger-schema.md`).

## 13. Changes, changelog and history
* The rulebook file, the ledgers and the changelog are in a public git repository; every change is a commit.
* A rule change needs a **changelog entry** (date, version, what changed, why, who proposed it, effective date) – format in `ledger-schema.md`.
* Past trades and snapshots are **append-only**. A mistake is corrected by a new, clearly marked correction row, never by editing history.
* The only exceptions that bypass the usual yearly cycle: a data/ISIN error, an instrument closure/merger, or a regulatory requirement – each still gets a dated changelog entry.

## 14. Where the ideas come from (borrowed – and not borrowed)
Details and sources: `strategy.md`, section "Inspiration".

| Idea | From | Where it lives in this rulebook |
|---|---|---|
| Be bold when others are fearful, but never forecast timing | Buffett, Templeton, Marks | §4 drop-buying tranches, §6 reserve, §12 no forecasting |
| Balance across economic environments, not one scenario | Dalio (All Weather) | §3 mix of equities, commodity-linked miners, gold, Bitcoin, cash; §10 quarterly regime-coverage check |
| Equity bias, low costs, disciplined rebalancing | Swensen | §3 (TERs in `universe.csv`), §7 bands |
| Barbell: safe reserve + capped bold bets; avoid ruin | Taleb | §3 caps, §6 floor, §8 hard cap |
| Test the thesis against evidence, cut mistakes; respect trends | Soros, Druckenmiller | §9 falsification tests, §5 200-day check on new money |
| Cycles exist; you can prepare, not predict | Marks | §4 steps, §12, quarterly cycle note (information only) |
| Valuation says something about long-horizon returns (slowly) | Shiller (CAPE) | §5 valuation dial for the invested share (minimum 50 % invested) |

**Deliberately not borrowed:** leverage (Dalio's levered bonds), long-bond ballast, illiquid private assets (Swensen), options/tail hedges (Taleb), shorting and concentrated macro bets (Soros, Druckenmiller), single-stock picking (Buffett, Templeton).

## 15. Worked example (using real data from 2026-12-08 closes; recomputed at launch)
Instrument: Global X Copper Miners (4COP.DE). 52-week high €64.99. 1-year volatility 46.6 % vs benchmark 13.6 % → ratio 3.43 → 10 % × 3.43 = 34 % → capped at **30 %**. T1 price = €64.99 × 0.70 = **€45.49**; T2 (−45 %) = €35.74; T3 (−60 %) = €26.00. Last close €45.455 is just below T1 → T1 fires: buy 15 % of the 5 % target = **0.75 % of NAV**.

**Under the dial (today's dial = 50 %):** targets are scaled by 50/88, so the copper target is 2.84 % of NAV and the T1 tranche is 15 % of that = **0.43 % of NAV**.
