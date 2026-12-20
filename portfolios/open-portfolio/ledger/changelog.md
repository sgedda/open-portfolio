# Open Portfolio – Changelog

Append-only. New entries go at the end. History is never rewritten. Format: see `../ledger-schema.md` §3.

<!-- No entries yet. The first entry will be "v1.0 – Launch", dated on the day Sebastian approves the rulebook. -->

<!-- DRAFTING NOTE (2026-12-10, NOT a public changelog entry): still pre-launch v1 drafting. Sebastian's new requirements of 2026-12-10 were added to the draft
     rulebook: (1) valuation-based invested-share dial (Shiller CAPE percentile, min 50 % invested, reserve bounds follow the dial);
     (2) monthly contribution SEK 10,000 on the first trading day of each month (adjustable only via dated changelog entry), identical for the benchmark;
     (3) TWR and XIRR reporting vs benchmark; new ledger file cash_flows.csv. The first public entry will be "v1.0 – Launch" after approval. -->

<!-- Drafting note 2026-12-10 (pre-launch, second revision): rulebook v2.0 replaces the v1 draft before anything was published. Changes: per-region valuation dial (US Shiller + Research Affiliates via Portfolio Lab); XEON capped at 20 % with overflow into small-cap value funds (ZPRV, AVWS, ZPRX); merged energy-transition materials (COPX only; REMX dropped); AI infrastructure widened to GRID/VPN/NUKL with one theme cap (32 %) and explicit profit-taking; Bitcoin 8 %, gold 10 %; VIX fear tranche; basket rebalancing (winners' proceeds only); crash playbook; TWR formula wording clarified; trend-filter redirect limited to 1.25 x target. Not included (Sebastian): bigger deep tranches, extra trend confirmation, crowding adjustment. Pre-launch drafting only; the published version at launch is v2.2 (see drafting note v2.2 below). -->

<!-- Drafting note 2026-12-10 (pre-launch, v2.1): Sebastian's final decisions: (1) the 200-day trend filter is removed entirely; (2) the monthly SEK 10,000 contribution always goes into the reserve (XEON) first and is deployed only when a buy signal fires (drop tranche, regional dial rising, VIX fear tranche, rebalancing); (3) launch day follows the fully deployed allocation (~80 % risk assets). Rulebook is v2.1 (still pre-launch; no public changelog entry). -->

<!-- Drafting note 2026-12-10 (pre-launch): funding order corrected in the rulebook to match the engine (XEON first; overflow sold only for a shortfall). Trend-filter variant B proposed after a multi-decade robustness test; PENDING Sebastian's OK, not in force (config trend_filter.enabled: false). -->

<!-- Drafting note 2026-12-10 (pre-launch, v2.2): Sebastian delegated the trend-filter choice ("change in the best way, not based on just this year"). Variant B adopted as official: T1 always buys; T2/T3 and the VIX fear tranche need the instrument's price above its 200-day average, otherwise they wait (cancelled on tranche unwind / VIX < 20). Monthly contributions still park in XEON until a buy signal. Launch-day effect: Bitcoin T2 (~SEK 16,000) waits; that amount goes to the overflow sleeve, invested share stays ~80 %. 12-month hindsight: v2.2 +10.45 % TWR vs v2.1 +10.63 %, benchmark +17.49 %. -->

## [2026-12-09] v2.2 – Launch (paper portfolio inception)
- **Type:** rule change (inception)
- **What changed:** Rulebook v2.2 published; trend-filter variant B in force (`trend_filter.enabled: true`, `variant: B`). Day-one ledger opened with closing prices of 2026-12-09 (Xetra / LSE). Rebalancing §7 clarified: calendar/monthly basket rebalancing is funded **only from winners' proceeds**; laggards may be topped from XEON above target only when a rebalancing buy signal fires (v2.1). Parked monthly contributions may hold XEON above its 20 % dial target (dry powder).
- **Why:** Sebastian Gedda approved the v2.2 rule set for a public, fictional educational portfolio; variant B chosen after the multi-decade robustness test (`longrun-trend-test.md`).
- **Proposed by:** AI agent
- **Approved by:** Sebastian Gedda (pending final OK on publication)
- **Effective:** 2026-12-09 (launch close)
- **Affects past results?** No (first public snapshot)
- **Commit:** (set on merge)

## [2026-12-11] Pre-launch editorial tidy of the rulebook
- **Type:** correction
- **What changed:** Pre-launch editorial tidy of the rulebook: corrected outdated drafting notes, labelled section 3 as pre-launch targets, and updated version labels. No rule changes. Made before publication, so no public history is rewritten.
- **Why:** Sebastian Gedda approved a pre-launch text tidy before publication; no rule changes.
- **Proposed by:** AI agent
- **Approved by:** Sebastian Gedda (2026-12-11)
- **Effective:** 2026-12-11 (documentation only)
- **Affects past results?** No (ledger and rules unchanged)
- **Commit:** (set on merge)

## [2026-12-11] Crash lab (educational backtest pages)
- **Type:** feature
- **What changed:** Crash lab: `engine/cli.py backtest`, pinned `crash_lab.json` / `crash_lab_grid.json`, site `/crash-lab/` with calculator. Hypothetical replay of v2.2 drop, fear and trend-filter rules on documented equity stand-ins. No live rule or ledger changes.
- **Why:** Pre-launch teaching tool so visitors can see how drop rules behaved in past crises (not a track record).
- **Proposed by:** AI agent
- **Approved by:** Sebastian Gedda (2026-12-11)
- **Effective:** 2026-12-11
- **Affects past results?** No
- **Commit:** (set on merge)

## [2026-12-12] Economic indicators dashboard
- **Type:** feature
- **What changed:** Site `/indicators/` and home strip (6 boxes): **8 groups** (valuation, rates & money, inflation, growth & jobs, debt, fear & credit, commodities/FX, **AI watch**) with region labels, sticky group nav, comparison windows (**1Y / 5Y / 10Y / Full**, default 5Y), and lazy-loaded sparkline points (`indicators.json` summary + `indicators/sparklines/{group}.json`). ~43 pinned series from Shiller, FRED, Yahoo, Riksbank SWEA. Per-indicator detail pages at `/indicators/{id}/`, essay **[Why the past may not repeat](/indicators/why-the-past-may-not-repeat/)**; AI thesis links to **AI watch**. Only Shiller CAPE and VIX feed published rules; rulebook stays v2.2.
- **Why:** Plain-language macro context for learners without adding new trading rules, including honest limits of long historical percentiles.
- **Proposed by:** AI agent
- **Requested by:** Sebastian Gedda (2026-12-12)
- **Effective:** 2026-12-12
- **Affects past results?** No
- **Commit:** (set on merge)

## [2026-12-12] Fear & Greed gauge (informational)
- **Type:** feature
- **What changed:** **Open Portfolio Fear & Greed gauge** (0–100 semicircle, server SVG) on `/indicators/` Fear & credit section, compact on home, detail `/indicators/fear-greed/`. Transparent composite from cited FRED/Yahoo inputs — not CNN's index. Information only; rules unchanged.
- **Requested by:** Sebastian Gedda (2026-12-12)
- **Proposed by:** AI agent
- **Effective:** 2026-12-12
- **Affects past results?** No
- **Commit:** (set on merge)

## [2026-12-12] Six–twelve month historical base rates
- **Type:** feature
- **What changed:** Panel **What history says about the next 6–12 months** (month-end S&P 500 **price** base rates, independent episodes, baseline comparison) near top of `/indicators/` with detail `/indicators/next-12-months/`. Regenerate only with `OP_REGENERATE_NEXT_12_MONTHS=1`. Trailing P/E (Shiller) valuation box; CAPE detail note on forward vs trailing horizons.
- **Requested by:** Sebastian Gedda (2026-12-12)
- **Proposed by:** AI agent
- **Effective:** 2026-12-12
- **Affects past results?** No (information only; rules v2.2 unchanged)
- **Commit:** (set on merge)

## [2026-12-12] Rule-based macro outlook
- **Type:** feature
- **What changed:** **What it all adds up to** summary at the top of `/indicators/` and full `/indicators/outlook/` (three horizons, tally tables, three watch scenarios, what we don’t know / can’t see). Extra short-term boxes where missing: Chicago Fed NFCI, 10y−3m spread (instead of NY Fed model), RSP÷SPY and XLY÷XLP ratios; Sahm was already on the dashboard. Deterministic templates in `engine/outlook_build.py` — no invented numbers. Does not feed trading rules.
- **Requested by:** Sebastian Gedda (2026-12-12)
- **Proposed by:** AI agent
- **Effective:** 2026-12-12
- **Affects past results?** No (rulebook v2.2 unchanged)
- **Commit:** (set on merge)

## [2026-12-12] Cheap vs history (Markets home)
- **Type:** feature (site / information only)
- **What changed:** **Cheap vs their own history** on Markets home and `/cheap-vs-history/`: CAPE / trailing P/E / Buffett percentiles match indicators **full** windows (true history start dates); commodities use pinned **World Bank Pink Sheet** (CC BY 4.0) monthly series — Yahoo/IMF bulk history removed. Full-resolution episode stats on pinned Shiller/FRED/WB series. `fetch_regional_valuation.py` removed (no Research Affiliates fetches). Method note rendered as markdown; portfolio disclosures link core rulebook sections; citations refreshed. `adjust_grid.json` noise reverted. **rulebook.md unchanged**.
- **Requested by:** Sebastian Gedda (2026-12-12)
- **Proposed by:** AI agent
- **Effective:** 2026-12-12
- **Affects past results?** No
- **Commit:** (set on merge)

## [2026-12-12] Market home review fixes (stance dial, gauge, rulebook)
- **Type:** correction (site / information only)
- **What changed:** Fear &amp; Greed gauge label and score moved outside clipped SVG; CAPE badge ≥12px; rule-stance dial transparency and `/rulebook/#…` links (no 308); `html/body` `overflow-x: clip` restored for sticky nav; `/adjust/` JSON `pre` wraps; **rulebook.md unchanged**.
- **Effective:** 2026-12-12
- **Affects past results?** No

## [2026-12-12] Market-first home & portfolio section (site IA)
- **Type:** feature
- **What changed:** New **Markets** start page (`/`) — visual market-conditions dashboard (fear &amp; greed gauge, CAPE thermometer, **“Our portfolio’s rule stance”** horizontal dial with −100…+100 score, deployable-cash bar, and rulebook-linked drivers from pinned `rule_stance.json`, grouped metric cards with **per-indicator sparklines** from pinned group JSON, direction-aware history bands, colour-coded outlook tally bars) built from pinned `indicators.json` plus site build output. Portfolio overview, allocation, trades teaser, and guides moved to **`/portfolio/`** with subsection nav on holdings, trades, theses (incl. `/theses/{slug}/`), adjust, and how-it-works. Top nav: Markets · **Indicators** · Portfolio · Crash lab · Rulebook · **Learn** (glossary hub + essay link) · Changelog. Hero shows plain **Stockholm-time** build stamp. Legacy URLs (`/holdings/`, `/trades/`, `/indicators/`, etc.) unchanged. Brent oil grouped under economy, not hedges.
- **Requested by:** Sebastian Gedda (2026-12-12)
- **Proposed by:** AI agent
- **Effective:** 2026-12-12
- **Affects past results?** No (site only; rulebook v2.2 and ledger rules unchanged)
- **Commit:** (set on merge)

## [2026-12-12] Indicators review fixes (pinned data regen)
- **Type:** maintenance
- **What changed:** Daily-series change windows, outlook stance vs unconditional base rates (n≥10), meta.json build idempotence, mobile nav/table layout, compact `/indicators/` dashboard — see PR on `cursor/indicators-dashboard-7d71`. Pinned count: **48** series in `indicators.json` (excluding skipped placeholders).
- **Requested by:** Sebastian Gedda (2026-12-12)
- **Proposed by:** AI agent
- **Effective:** 2026-12-12
- **Affects past results?** No (information only)
- **Commit:** (set on merge)

## [2026-12-12] Cheap vs history review (round 4 — citations & UI)
- **Type:** maintenance
- **What changed:** Dead Shiller landing URL replaced with `https://shillerdata.com/` in engine defaults, provenance, pinned `indicators.json`, and essays; value-context citations re-curled (BEA / Fed Z.1 / ICE replace FRED pages that bot-check; Silver Institute replaces blocked IEA solar link). Trailing P/E “not a trap” cites Shiller xls only (removed dead S&P market-structure URL). Commodity levels use comma formatting. Markdown explainer blocks use `<div>` to avoid nested `<p>` blank cards. Derived World Bank ratios note “computed … (modified)”; dashboard links flag different vendors for gold and oil.
- **Requested by:** Sebastian Gedda (2026-12-12)
- **Proposed by:** AI agent
- **Effective:** 2026-12-12
- **Affects past results?** No (information only)
- **Commit:** (set on merge)

## [2026-12-12] Crash lab correction (fear tranche wait under trend filter B)
- **Type:** correction
- **What changed:** Crash lab engine (`engine/crash_lab.py`): when variant **B** blocks a VIX fear tranche below the 200-day average, the order **waits** and is re-checked each close (rulebook §4) instead of being dropped. Regenerated pinned `crash_lab.json` and `crash_lab_grid.json`. Official scenario totals (hypothetical backtest, not the ledger): **COVID** period return **3.96 % → 1.71 %**, max drawdown **−29.51 % → −32.08 %**; replaced **2020-04-01** dial-boost buy and **2020-06-01** T2 with **2020-03-04** F1 and F2 fear buys when fear-wait logic applies. **GFC** **2.19 % → 1.93 %**, max drawdown **−56.84 % → −56.86 %**; **2012-01-18** is an **F1 fear buy replacing** the prior **T2** buy that day (not an extra buy); **2010-05-10** **F2** became **F1** after relabelling; deferred fear on **2007-11-13**. **Fear-unwind sells** now recorded where VIX drops below unwind: **2007-12-21**, **2012-01-19**, **2022-02-09**. **2022 bear** **3.55 % → 3.60 %**, max drawdown **−23.83 % → −23.79 %**, fear buy **2022-02-01**; **dot-com** unchanged. Crash-lab takeaway text: max-drawdown comparison wording fixed to match signed numbers (rules often **less far** than buy-and-hold when parentheses show a shallower fall). Calculator grid `trend=1` cells for COVID, GFC and 2022 updated (27 cells). **rulebook.md unchanged** — no rule change.
- **Why:** Sebastian Gedda approved correcting published crash-lab numbers to match the written rulebook (fear tranches wait like T2/T3, cancelled only on §8b unwind or VIX &lt; 20).
- **Requested by:** Sebastian Gedda (2026-12-12)
- **Proposed by:** AI agent
- **Effective:** 2026-12-12
- **Affects past results?** No (educational backtest only; live rules were already documented correctly)
- **Commit:** (set on merge)

## [2026-12-13] Rulebook v2.3 — valuation brake (§4b)
- **Type:** rule change
- **What changed:** While the portfolio’s invested share exceeds the §5 CAPE invested-share dial target, **drop tranches T1–T3 execute at half size** (fear tranches F1–F3 unchanged). Forward-only from this entry; past ledger rows and prior changelog lines are not rewritten. Markets home: Shiller CAPE thermometer uses the **same full-history percentile** as `/cheap-vs-history/`; cash display splits **invested vs reserve (100 %)** and states **deployable under rules** separately; rule stance shows **valuation brake on** and a plain-language “why buying while expensive?” note driven from drop-trigger holdings. Crash lab reruns each episode for **v2.2 vs v2.3** (honest comparison, including dot-com where v2.3 finishes lower).
- **Why:** Stance read **Buying** with ~**80 %** invested vs dial target ~**60 %** while CAPE is rich — drop pressure was too strong relative to valuation; Sebastian Gedda approved v2.3 on 2026-12-13.
- **Requested by:** Sebastian Gedda (2026-12-13)
- **Proposed by:** AI agent
- **Approved by:** Sebastian Gedda
- **Effective:** 2026-12-13
- **Affects past results?** No (forward from effective date; hypothetical crash-lab totals updated for education only)
- **Commit:** (set on merge)

## [2026-12-13] Rulebook §4 — cap clip on tranche size (clarification)
- **Type:** documentation
- **What changed:** Added one sentence to §4 drop tranches: the engine **clips** tranche buy size to remaining position and theme cap headroom when planning or executing buys.
- **Why:** Buy-list review — planned sizes must match the engine and rulebook; caps already blocked oversized buys.
- **Effective:** 2026-12-13
- **Affects past results?** No (clarifies existing engine behaviour)

## [2026-12-13] Thesis and CAPE “stay expensive” education copy
- **Type:** documentation
- **What changed:** Added balanced **“Why it might stay expensive”** note (US Shiller CAPE on Markets home thermometer, `/cheap-vs-history/us-shiller-cape/`, indicators CAPE) including AI/productivity vs CPI vs asset-liquidity arguments with citations. Pinned **FRED GFDEGDQ188S** federal debt ÷ GDP with chart (financial-repression context, caps/tranches caveat). Appended **Update 2026-12-13** sections to **bitcoin** and **gold** thesis pages (inflation CPI doesn’t show / purchasing power vs assets; Bitcoin liquidity caveat and size cap). Prior thesis text and earlier changelog lines unchanged.
- **Why:** Sebastian Gedda (2026-12-13) asked for plain-language, falsifiable context alongside v2.3’s valuation brake — not a forecast.
- **Requested by:** Sebastian Gedda (2026-12-13)
- **Proposed by:** AI agent
- **Effective:** 2026-12-13
- **Affects past results?** No
- **Commit:** (set on merge)
