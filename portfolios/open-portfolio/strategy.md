# Strategy – levers, evidence, risks and inspiration

*Draft v2.2 (2026-12-10). Fictional (paper-money), educational portfolio; not investment advice.*

## 0. The honest starting point

**Beating the MSCI ACWI by ~2× over a full cycle, with no leverage, shorting or options, is ambitious.** Plain arithmetic (hypothetical numbers): if the benchmark compounds at 7 % a year, "2×" means ~14 % a year for a decade or more. Without leverage the only ways to get there are (a) *more market risk* (higher beta – which also loses more in bear markets), and/or (b) *skill/edge* (rules that systematically buy cheaper, rebalance well, avoid big mistakes). Edge (b) is hard to prove and may be small; (a) is a bet that can backfire.

Data point from our own files (illustration only, hindsight, **not a track record**; `research/legacy-scripts/portfolio_stats.py` [local data cache]): the *static* v1 target mix, rebalanced daily, over the last 12 months to 2026-12-08, returned **+6.8 %** vs **+14.7 %** for the ACWI ETF, with higher volatility (**18.4 %** vs 13.7 %) and a deeper drawdown (**−15.3 %** vs −8.6 %); its beta to the ACWI ETF was **1.24** and correlation **0.92**. The main drags were Bitcoin (−49 %) and Rare Earth (−34 %); the main helpers were Healthcare Innovation (+36 %) and Semiconductors (+35 %). One year says very little, but it shows that bolder themes cut both ways and that a beta of ~1.2 alone cannot produce 2× returns. **The plan therefore expects to need the drop-buying rule and rebalancing to add return, and accepts that it may not.**

Hypothetical stress arithmetic (not forecasts): if at target weights all core holdings fell 30 %, all satellites 50 % and the reserve 0 %, NAV would fall about 36 % (0.38×30 + 0.50×50 = 11.4 + 25.0). A 30 % world-equity fall alone would cost the benchmark ~30 %. The reserve and caps limit but do not remove deep drawdowns; the portfolio will have years where it badly trails or deeply falls.

---

## 1. Strategy levers

### Lever 1 – Volatility-scaled drop-buying in steps (the core rule)
* **How it works here:** rulebook §4 – triggers = 10 % × (vol ÷ benchmark vol), floor 8 %, cap 30 %; three tranches (1.0/1.5/2.0 × trigger); funded from a reserve.
* **Expected effect:** buys more when assets are cheaper than recent history; modest if drawdowns are followed by recoveries, negative if drawdowns are the start of lasting declines. Scaling by volatility avoids buying "dips" in a volatile asset that are just normal noise.
* **Evidence:** supportive in spirit – *Moreira & Muir (2017), "Volatility-Managed Portfolios", Journal of Finance 72(4)* find volatility information is useful for sizing risk. **Contrary evidence:** *George & Hwang (2004), "The 52-Week High and Momentum Investing", Journal of Finance 59(5)* find stocks near their 52-week high tend to outperform those far from it – i.e. "buying far from the high" can lose to momentum; *Moskowitz, Ooi & Pedersen (2012), "Time Series Momentum", Journal of Financial Economics 104(2)* document trend persistence over 1–12 months across asset classes. Buying dips has no free lunch.
* **Risks:** catching falling knives; the 52-week lookback means a long bear market keeps "resetting" highs downward. Mitigations: steps, caps, thesis falsification halts (§9), quarterly freeze of triggers.

### Lever 2 – Growth / higher-beta tilt
* **How:** 38 % core is split 20 % World / 10 % Nasdaq-100 / 8 % EM; satellites add semiconductors and thematic equity. Portfolio beta to the ACWI ETF was ≈ 1.24 in the last year (static mix).
* **Expected effect:** in a rising market, higher beta lifts returns; that is *risk*, not skill.
* **Evidence:** *Frazzini & Pedersen (2014), "Betting Against Beta", Journal of Financial Economics 111(1)* argue that high-beta assets are **not** rewarded proportionally (low-beta assets have had better risk-adjusted returns). So a tilt toward beta is a bet on market direction.
* **Risks:** deeper drawdowns; overlapping US tech exposure (Nasdaq-100 ↔ semis correlation **0.88** over 1 year). We cap CNDX + VVSM at 32 % together.

### Lever 3 – Trend filter for new money – **removed in v2.1; limited form (variant B) official since v2.2**
* Sebastian decided on 2026-12-10 to remove the 200-day trend filter completely (v2.1). No buy (drop tranche, dial deployment, fear tranche, rebalancing, contribution) was filtered by trend any more under v2.1. **v2.2** adds back a limited filter (variant B): only T2/T3 and the VIX fear tranche wait for the price to be above the 200-day average; T1 and all deployments stay unfiltered. Consequence on launch day: the launch allocation is fully deployed (≈ 80 % risk assets) instead of ≈ 57 %.
* Evidence for/against trend filters (Faber 2007; Jegadeesh & Titman 1993; George & Hwang 2004) is kept here for the record only.

* **Multi-decade check (2026-12-10, `longrun-trend-test.md`):** on proxy histories from 2000 (windows around the dot-com crash, GFC, 2013–19 bull, 2020, 2022, AI boom) the trend variants are close: no filter (A) and "T1 always buys, T2/T3/fear tranche need price above the 200-day average" (B) are statistically indistinguishable (mean Δ CAGR ≈ 0, B has ~0.3 pp lower volatility and better 25-year drawdown/recovery); the old "filter all buys" rule (C) is the least robust. **Decision (2026-12-10):** Sebastian delegated the choice ("change in the best way, not based on just this year"; "don't make all judgments from historic data"). **Variant B is official from v2.2 (pre-launch):** T1 always buys; T2/T3 and the VIX fear tranche need the price above its 200-day average, otherwise they wait; monthly contributions park in XEON until a buy signal. It was chosen for robustness across historical windows *and* forward-looking scenarios (§5b), not for the last 12 months.

### Lever 3b – Parked monthly contributions (v2.1)
* The monthly SEK 10,000 goes into XEON and is deployed only when a buy signal fires: drop tranche, regional dial rising, VIX fear tranche, rebalancing (rulebook §6a). Hindsight effect (12 months, same engine): TWR +10.63 % (parked) vs +10.67 % (old rule: monthly deployment of contributions) – negligible in a year without a dial rise.

### Lever 4 – Factor tilts (small-cap value) – **adopted in v2 as the overflow sleeve**
* **How:** the part of the portfolio the dial does not put into the strategy mix, above the 20 % reserve cap, goes to the cheapest-valued corners: US small-cap value (ZPRV), global small-cap value (AVWS) and Europe small-cap value (ZPRX), weighted by how cheap their region is on the same CAPE source (rulebook §6). Today that is 19.8 % of NAV.
* **Expected effect:** historically positive premia, but smaller and less reliable than in early studies; here the main purpose is to avoid holding cash above 20 % when the market is expensive, and to be *somewhere cheap* instead.
* **Evidence:** *Fama & French (1993), Journal of Financial Economics 33(1)*; *Asness, Moskowitz & Pedersen (2013), Journal of Finance 68(3)*. Premia have been unstable; value had long weak spells. Valuation today (Research Affiliates CAPE via Portfolio Lab, 2026-11-30): US Small 18.0 (17th percentile of its history), Developed Markets Small 23.6 (32nd), Dev ex US Small 22.1 (32nd).
* **Risks:** in the 12-month hindsight the overflow lagged the benchmark; AVWS is actively managed with only ~14 months of history (launched 2024-09-25); the ZPRX valuation uses a "Dev ex US Small" proxy.

### Lever 5 – Rebalancing bonus from volatile, imperfectly correlated assets
* **How:** gold (7 %), Bitcoin (8 %), India (7 %) and the commodity miners are volatile and only partly correlated with the core. Monthly band checks trim winners to target (§7–§8); proceeds go to the reserve, which then funds drops.
* **Expected effect:** a "rebalancing bonus" can add a little to long-run return when assets are volatile and not perfectly correlated, because you systematically sell strength and buy weakness. It is small and not guaranteed.
* **Evidence:** *Booth & Fama (1992), "Diversification Returns and Asset Contributions", Financial Analysts Journal 48(3)*; *Erb & Harvey (2013), "The Golden Dilemma", Financial Analysts Journal 69(4)* (gold's long-run real return is low; its case is diversification, not return). Our data: 1-year correlations with the ACWI ETF – Bitcoin 0.49, gold 0.41, India 0.38, Healthcare 0.47, copper miners 0.64 (rolling correlations rise in crises).
* **Risks:** correlations jump in crashes; Bitcoin and gold may drift for years; the bonus is a second-order effect.

**v2 update – explicit rule and real correlations.** Rulebook §7 now rebalances a four-member basket (Bitcoin, gold, EM, AI) every quarter (±10 % relative bands) and monthly on a ±30 % band, topping up laggards only from winners' proceeds. 1-year daily SEK-return correlations (`portfolios/open-portfolio/data/correlation_1y.csv`, 252 days to 2026-12-08): BTC–gold 0.33, BTC–EIMI 0.42, BTC–VVSM 0.38, gold–EIMI 0.43, gold–VVSM 0.31, NDIA–VVSM 0.16, but **EIMI–VVSM 0.86** and VVSM–GRID 0.87, VVSM–NUKL 0.67, VVSM–VPN 0.79. So Bitcoin, gold and India are genuinely different from AI; EM is not (it holds the same chip leaders), and the AI funds are largely one bet. Hindsight effect of the rule: about +0.5 pp TWR over 12 months, which is within noise.

### Lever 6 – Reserve size versus cash drag
* **How (v2):** unallocated share = 100 % − invested share (rulebook §5). The XEON reserve is **capped at 20 %**; anything above goes into the overflow sleeve (Lever 4). Today: 39.8 % unallocated → XEON 20 %, overflow 19.8 %.
* **Expected effect:** the reserve buys drops without selling anything, but earns far less than equities in a rising market. Hypothetical arithmetic: if equities earn 8 % and cash 2 %, every 10 % of the portfolio in cash costs about 0.6 pp a year.
* **Evidence:** Vanguard Research, *"Dollar-cost averaging just means taking risk later"* (2012) – lump-sum investing beat staged investing in most historical periods tested, because markets rise more often than they fall. This is a real argument against our large launch reserve; we accept it for behavioural/philosophical reasons and to honour the rule.
* **Risks:** persistent cash drag in a bull market; a 20 % reserve is a *drag-versus-optionality* trade-off (v2 holds 40 % as 'powder' = XEON + overflow). The zone rules (§6) stop the reserve from being spent too fast.

### Lever 7 – Profit-taking and tranche-unwinding discipline
* **How:** trim above 1.5× target back to 1.25×; sell tranche units when the drawdown has recovered to 0.25 × trigger; proceeds refill the reserve (§8).
* **Expected effect:** converts mean-reversion gains back into dry powder and prevents satellites from taking over the portfolio. Can cut winners early in strong trends (cost of discipline).
* **Evidence:** conceptually the same as rebalancing (Lever 5); no separate evidence claimed.

### Lever 8 – Theme rotation (not adopted as an active lever)
* **How it would work:** shift weight each quarter to the theme with the best momentum.
* **Evidence:** industry/asset momentum exists in academic studies (Jegadeesh & Titman 1993; Moskowitz, Ooi & Pedersen 2012), but implementation costs, whipsaws and fund-level thematic crowding reduce the case for a *rule-based* rotation of thematic ETFs.
* **Decision:** no automatic rotation. Themes change only via (a) a failed falsification test (§9) or (b) the yearly review, always through a dated changelog entry.

---

### Lever 9 – Per-region valuation dial for the invested share (v2, 2026-12-10)
* **How:** each region has its own CAPE percentile → d = 95/85/70/60/50 % (US: Shiller, trailing 30 years; other regions: Research Affiliates CAPE via Portfolio Lab, own full history). Invested share = Σ weight × d (+ Bitcoin and gold undialled) + drawdown boost, clamped 50–95 %. Today: US 50 %, Europe 50 % (80.3rd percentile – borderline), Japan **70 %** (43.8th), EM 50 %, India 50 %, all-country (COPX) 50 % → **I = 60.2 %** (rulebook §5.3).
* **Expected effect:** holds back money in expensive regions, keeps more in the cheaper ones (Japan), and sends what is held back into cheap corners instead of cash. Valuation predicts long-horizon returns only weakly and slowly; CAPE can stay high for a decade.
* **Evidence:** Shiller, *Irrational Exuberance* (2000 and later editions); Research Affiliates publishes the CAPE series (we use a free third-party republication – licence unclear, derived readings only).
* **Risks:** cash/overflow drag in a bull market; no free monthly history for non-US regions (hindsight holds them constant = look-ahead); percentile definitions differ between the US and the rest; bands are judgement calls.

### Lever 10 – Fear tranche (VIX) – new in v2
* **How:** extra buy of +5 / +10 / +15 % of equity targets when the VIX closes ≥ 28 / 35 / 45 (91st / 98th / 99th percentile of 2016–2026), sold again when the VIX is below 20 (rulebook §4a). Data: Cboe's free official VIX history.
* **Expected effect:** buys in the days of maximum fear, which is often near short-term lows, but fear can also persist or grow (2008, 2020). **Evidence:** conceptual only (Buffett 2008 op-ed, Marks); we cite no performance statistic. Hindsight: the tranche fired on 2026-03-10, 2026-11-06, 2026-11-20 (F1) and 2026-11-23 (F2); removing it changed TWR by about −0.4 pp (i.e. it helped slightly), noise-level.
* **Gaps:** VSTOXX (no free feed found) and CNN Fear & Greed (automated requests blocked, HTTP 418) are not used.

### Lever 11 – AI value chain, not just chips (v2)
* **How:** AI infrastructure is the largest satellite (26 % of the strategy mix; today 13.0 % of NAV at the US dial of 50 %; cap 32 %), split over semiconductors (VVSM 13), power/grid (GRID 6), data centres (VPN 3) and nuclear/uranium (NUKL 4). One combined theme cap, drop-buying through vol-scaled triggers, and an explicit profit-taking rule (trim from 1.35× to 1.15× of the theme target; rulebook §8d). Cooling: no dedicated liquid UCITS ETF was identified in this research, so none was added.
* **Evidence and risk:** see `theses/ai-infrastructure.md` (hyperscaler capex, IEA demand, the semis valuation reset, concentration, and the falsification tests). Correlations inside the theme are high (0.63–0.87), so it is closer to one bet than four.

### Lever 12 – Pre-written crash playbook (v2)
Public page `crash-playbook.md`: what is bought at benchmark −20 / −30 / −40 %, in which order, and what the reserve can and cannot pay. It adds no new trading rule; it makes the existing ones concrete.

## 2. Recommended mix (v2) and where it sits in the rulebook

| Lever | In v2? | Rulebook |
|---|---|---|
| 1 Vol-scaled drop-buying (unchanged sizes) | **Yes – the engine** | §4 |
| 2 Growth/higher-beta tilt | **Yes, concentrated in AI infrastructure (26 % of mix)** | §3 |
| 3 Trend filter for new money | **Variant B official (v2.2): T2/T3/fear tranche only** | §4 |
| 4 Small-cap value | **Yes – overflow sleeve** | §6 |
| 5 Rebalancing bonus (BTC, gold, EM, AI) | **Yes – calendar + bands** | §7 |
| 6 Reserve capped at 20 %, overflow beyond | **Yes** | §6 |
| 7 Profit-taking, tranche unwinding, AI trim | **Yes** | §8 |
| 8 Theme rotation | No | §9 |
| 9 Per-region valuation dial (50–95 %) | **Yes** | §5 |
| 10 VIX fear tranche | **Yes** | §4a |
| 11 AI value chain broadened | **Yes** | §3, §8d |
| 12 Crash playbook | **Yes (public page)** | §16 |

**Strategy mix (sums to 100 %):** core 39 % (CSPX 14, CNDX 6, Europe 7, Japan 6, EM 6) + AI infrastructure 26 % (VVSM 13, GRID 6, VPN 3, NUKL 4) + India 5 + energy-transition materials 6 + healthcare 6 + Bitcoin 8 + gold 10. The dial decides how much of it is held (today 60.2 % of NAV), the rest is XEON (max 20 %) plus overflow. Fewer, bigger bets: copper and rare earths merged into one theme (REMX dropped), AI up from 12/88 to 26/100, gold 10 %, Bitcoin 8 %.

---

## 5. Hindsight check, 12 months – rulebook v2.2 – NOT a track record

`python engine/cli.py hindsight` (engine `engine/engine.py`, parameters from `portfolio.config.yaml`) → `portfolios/open-portfolio/data/hindsight_v2.json`. Window **2025-12-08 → 2026-12-08** (250 trading days). Real data: Yahoo daily closes, Yahoo FX → SEK, Shiller monthly CAPE (lag rule), Cboe VIX. Start SEK 1,000,000 + SEK 10,000 on the first trading day of each month (12 contributions, SEK 1,120,000 in total); the benchmark gets identical flows on identical dates. Rows (a) and (b) and the v2.1 reference row use the v2.1 rules (no trend filter); the official row (b+) uses **v2.2 rules: trend-filter variant B** (T1 always buys; T2/T3 and fear tranches need price > 200-day average). All rows: **contributions parked in XEON and deployed only by buy signals** (drop tranches, VIX fear tranche, rebalancing; the dial did not rise in the window), quarterly-frozen triggers, trims, caps, 0.10 % costs.

| Version | End value (SEK) | TWR | XIRR | Max drawdown | Risk-asset share at end* |
|---|---|---|---|---|---|
| (a) previous version (v1 mix, US-only dial) | 1,199,865 | **+7.82 %** | **+7.56 %** | -9.8 % | 51 % |
| (b) v2 design without edge additions | 1,226,996 | **+10.57 %** | **+10.13 %** | -12.1 % | 77 % |
| **(b+) v2.2 = v2.1 + trend-filter variant B (official)** | 1,226,083 | **+10.45 %** | **+10.04 %** | -12.1 % | 78 % |
| (b+) reference: v2.1, no trend filter | 1,228,009 | +10.63 % | +10.23 % | -12.4 % | 78 % |
| (c) benchmark (ACWI ETF, same flows) | 1,303,797 | **+17.49 %** | **+17.41 %** | -8.8 % | 100 % |

*Risk-asset share = everything except XEON (includes overflow funds).

Effect of variant B in this window (v2+ design, parked contributions): v2.1 (no filter) +10.63 % → v2.2 (B) **+10.45 %** TWR (−0.18 pp); max drawdown −12.4 % → −12.1 %. Under B the Bitcoin T2 moved from 2026-02-04 to 2026-08-21 and the India T2/T3 to 2026-11-02. This one year is **not** the basis of the decision (§5b, `longrun-trend-test.md`).

Sensitivity of the contribution rule under v2.2 (B): parked contributions + rebalancing may use parked reserve → +10.45 % TWR; rebalancing only from winners' proceeds → +9.96 %; old rule (monthly deployment of the contribution to targets) → +10.65 %.

**Compared with the v2.0 run** (which still had the 200-day filter and monthly deployment of contributions): v1 +10.23 %, v2 +14.84 %, v2+ +14.37 %, benchmark +17.49 % TWR. Under v2.1 all versions are lower. Re-running both rule sets in the same engine (same data) isolates the cause: **removing the 200-day trend filter**. With the old filter switched back on (satellites below their 200-day average get no new deployment money; that money goes to the core funds instead) the engine gives v1 +10.83 %, v2 +14.43 %, v2+ +14.47 % – close to the old report. Switching it off gives v1 +7.82 %, v2 +10.60 %, v2+ +10.67 %. The parked-contribution rule alone changes TWR by only about 0.04 pp (v2.1 +10.63 % vs +10.67 % with monthly deployment). Market data are unchanged (prices, FX, CAPE and VIX files are identical to the earlier run). The small remaining difference to the old report (v1 +10.23 %, v2 +14.84 %, v2+ +14.37 %) comes from details of the old filter implementation that no longer exist in the code (e.g. how filtered money was split among core funds); the old engine version is not preserved, so it cannot be reproduced exactly.

**Reading it honestly**
* All versions **trail the benchmark** over these 12 months. Parking contributions in cash costs return in a rising market; it is dry powder for the buy signals.
* **Look-ahead and gaps:** non-US valuation percentiles are held at the 2026-11-30 reading for the whole window (no free monthly history); the instrument list is chosen with today's knowledge; AVWS has only ~14 months of history; US dial stayed at 50 % all year.

---

## 5b. Why we don't just trust the backtest

* **History is recent-biased and regime-bound.** Most of what we can test is the post-2008, low-rate, US-led, tech-dominated period. The AI buildout may bring faster moves, new sector leadership and productivity shifts that no past window contains; a rule that looked good (or bad) in 2000–2026 can fail in a regime that has not happened yet.
* **Few independent episodes.** Six non-overlapping windows with a handful of crashes is not statistical proof; differences of ±1 pp CAGR are inside the noise (overlapping windows are not independent).
* **Proxies, not the real funds.** Several sleeves are weak proxies, there is no regional CAPE history, benchmark and overflow proxies are price indices, gold before 2000-08 and the AI-era instruments (uranium, grid, data-centre REITs, BTC) have short or no history (`longrun-trend-test.md`).
* **Look-ahead and survivorship.** The instrument list is chosen with today's knowledge.
* **So we use it as a sanity check, not an optimiser:** "does a rule break in a crash?" We did not tune any parameter on it, we compare *fixed* variants, we look at the **worst-case regret** across windows rather than the best result in one, and we pair it with scenario reasoning (AI boom continues, AI bubble bursts, stagflation/high rates, fast V-crash, slow grinding bear, new sector leadership – table in `longrun-trend-test.md`). Where the evidence is thin we prefer the simpler rule and the one whose downside is bounded (variant B affects only T2/T3/fear tranches, at most 45 % of a position's target in the first two cases).
* **The decision rule:** the official portfolio changes only through a dated changelog entry approved by Sebastian; backtests inform that decision, they do not make it.
* **Outcome (v2.2):** the trend-filter choice (variant B) rests on this combination – multi-decade windows, worst-case regret, and forward-looking scenarios (AI boom continues, AI bubble bursts, stagflation, fast V-crash, slow grinding bear, new sector leadership; table in `longrun-trend-test.md`). In the last 12 months B is slightly behind no filter (+10.45 % vs +10.63 % TWR), which we accept.

## 6. Considered for later (not in v2)
* **Contrarian crowding adjustment** (a theme's cap shrinks when overcrowded and grows when abandoned, measured with price-only proxies such as % above the 200-day average or 1-year return percentile): Sebastian decided to **wait**; not in the rulebook.
* **Bigger deep tranches / extra trend confirmation** beyond what the rulebook already has: not applied (Sebastian's decision 2026-12-10). The 200-day trend filter that existed was removed entirely in v2.1; v2.2 re-introduced it only for T2/T3 and the fear tranche (variant B).
* VSTOXX and CNN Fear & Greed as additional fear inputs, if a free, reliably fetchable source appears; a liquid UCITS fund for data-centre cooling, if one is launched.

---

## 3. Inspiration – what we borrow and what we deliberately do not

| Investor | Core idea (1–2 sentences) | Source | Borrowed into the rulebook | Deliberately **not** borrowed |
|---|---|---|---|---|
| **Ray Dalio** | Asset classes behave differently in different growth/inflation environments, so build a portfolio balanced across those environments rather than betting on one forecast ("All Weather"). Debt cycles drive long swings: borrowing booms end in deleveraging. | Bridgewater, *The All Weather Story* (Jan 2012, bridgewater.com/research-and-insights/the-all-weather-story); Ray Dalio, *Principles for Navigating Big Debt Crises* (Bridgewater, 2018) | **Regime coverage:** growth ↑↓ × inflation ↑↓ are all covered – equities (growth), copper/strategic metals + gold + EM (inflation/commodity-linked growth), gold + Bitcoin (monetary stress), reserve cash (growth bust/liquidity). A **quarterly regime-coverage check** (informational, no tactical trades) is added in rulebook §10. Our reserve and caps echo "don't depend on one scenario". | **Leverage on low-risk assets** (risk parity levers bonds up to equity-like risk – prohibited here). **Long-term government bonds** as a core ballast: unlevered, they offer low return for the 2× aim and bring duration risk, so v1 uses an overnight-rate fund instead. No macro forecasting or debt-cycle timing. |
| **Warren Buffett** | Fear and greed come in unpredictable waves; be cautious when others are greedy, bold when they are fearful – without forecasting timing. | Berkshire Hathaway 1986 shareholder letter ("…be fearful when others are greedy and to be greedy only when others are fearful", berkshirehathaway.com/letters/1986.html); Buffett, "Buy American. I Am.", *The New York Times*, 16 Oct 2008 | The **whole drop-buying rule** and holding **dry powder** (reserve) to act when others sell. No timing forecasts. | Individual stock picking, concentrated holdings, owning businesses outright. |
| **John Templeton** | Buy at "maximum pessimism", diversify globally, look where others won't. | Sir John Templeton, *16 Rules for Investment Success* (1993; reprinted by Franklin Templeton, franklintempleton.com/forms-literature/download/TL-R16) – e.g. "buy when things look darkest"; frequently quoted: "the time of maximum pessimism is the best time to buy" (credit to Templeton, *The Templeton Touch* maxims) | Contrarian **tranches that scale with the depth of the drop**; global scope (World, EM, India). | Frontier markets in v1 (no liquid physical UCITS funds exist – see `theses/emerging-growth-india.md`); concentrated stock picking. |
| **David Swensen** | Equity-heavy, widely diversified portfolios with disciplined rebalancing and low costs beat trying to time markets or pick managers. | David Swensen, *Pioneering Portfolio Management* (Free Press, 2000, rev. 2009); *Unconventional Success* (Free Press, 2005) | Equity orientation (≈ 88 % risk assets), **disciplined rebalancing bands** (rulebook §7), **cost awareness** (TERs listed; core funds ≤ 0.30 %), diversified sleeves. | The Yale model's **illiquid private assets** (venture, buyout, hedge funds) – prohibited; active manager selection. |
| **Howard Marks** | Markets move in cycles driven by investor psychology (a pendulum); you cannot predict the future but can prepare by controlling risk and buying when prices are low relative to value. | Howard Marks, *The Most Important Thing* (Columbia Business School Publishing, 2011); Oaktree memo *You Can't Predict. You Can Prepare.* (Nov 2001); *Mastering the Market Cycle* (2018) | Rule-based **no forecasting** (rulebook §12); risk defined as possible permanent loss → **caps and falsification tests**; buy in steps because the bottom is unknowable; a quarterly "where are we in the cycle" note for readers (information only). | Credit/distressed investing; discretionary judgement on cycle timing. |
| **Nassim N. Taleb** | A "barbell" – very safe assets plus small bold bets – gives protection against ruin with exposure to large positive surprises; avoid hidden fragility. | N. N. Taleb, *Antifragile* (Random House, 2012), chapters on the barbell; *The Black Swan* (2007) | **Barbell shape:** reserve + core on one side, capped, bold satellites on the other; **hard per-position and per-theme caps** so no single bet can ruin the portfolio; clear max-loss arithmetic (see §0). | Options and tail-hedging overlays (prohibited); extreme 90/10 barbell (it would not reach the return goal). |
| **George Soros / Stanley Druckenmiller** | Soros: market prices and fundamentals influence each other (reflexivity), so test your hypothesis against evidence and cut mistakes quickly. Druckenmiller: pay attention to liquidity and trends, and bet bigger when conviction is high. | George Soros, *The Alchemy of Finance* (Wiley, 1987); Jack Schwager, *The New Market Wizards* (HarperBusiness, 1992), Druckenmiller interview | **Falsification tests** for each thesis and the "admit and act" exit rule (§9); larger weight for the highest-conviction theme (AI) within caps. | Leverage, concentrated macro bets, shorting, currency speculation. |

*No track-record statistics of these investors are quoted on purpose; this is a list of ideas, not an endorsement of any person or claim of similar results.*

---

## 4. Sources (as cited above)

* Bridgewater Associates, *The All Weather Story*, January 2012. https://www.bridgewater.com/research-and-insights/the-all-weather-story
* Dalio, R., *Principles for Navigating Big Debt Crises*, Bridgewater, 2018.
* Berkshire Hathaway, Chairman's Letter 1986. https://berkshirehathaway.com/letters/1986.html
* Buffett, W., "Buy American. I Am.", The New York Times, 2008-10-16. https://www.nytimes.com/2008/10/17/opinion/17buffett.html
* Templeton, J., *16 Rules for Investment Success* (reprinted by Franklin Templeton). https://www.franklintempleton.com/forms-literature/download/TL-R16
* Swensen, D., *Pioneering Portfolio Management* (2000/2009) and *Unconventional Success* (2005).
* Marks, H., *The Most Important Thing* (2011); *Mastering the Market Cycle* (2018); Oaktree memo "You Can't Predict. You Can Prepare." (2001).
* Taleb, N. N., *Antifragile* (2012); *The Black Swan* (2007).
* Soros, G., *The Alchemy of Finance* (1987); Schwager, J., *The New Market Wizards* (1992).
* Fama & French (1993); Jegadeesh & Titman (1993); George & Hwang (2004); Faber (2007); Booth & Fama (1992); Erb & Harvey (2013); Asness, Moskowitz & Pedersen (2013); Moskowitz, Ooi & Pedersen (2012); Frazzini & Pedersen (2014); Moreira & Muir (2017) – full citations in §1. Vanguard Research (2012), "Dollar-cost averaging just means taking risk later".
* Our own computations: `engine/fetch_vol.py`, `engine/portfolio_stats.py`, data from Yahoo Finance (fetched 2026-12-10, Europe/Stockholm).

*Citation note: academic papers and books were cited from memory of the bibliographic record (authors, year, journal); only the Bridgewater, Berkshire, NYT, Franklin Templeton and regulatory pages were opened and read for this draft. Page numbers/DOIs should be added before publication.*
