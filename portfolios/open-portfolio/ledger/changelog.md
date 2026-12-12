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
- **What changed:** Site `/indicators/` and a home-page context strip: beginner taglines, low/typical/high bands, comparison windows (**1Y / 5Y / 10Y / Full**, default 5Y), sparklines, and anchored “Read more” sections. Pinned `site/public/data/indicators.json` from `engine/indicators.py` (Shiller, FRED, Yahoo, Riksbank SWEA) with precomputed window stats. Added educational essay **[Why the past may not repeat](/indicators/#why-past-may-not-repeat)** (cited sources, both sides — not data or advice), linked from CAPE read-more and Crash lab intro. Only Shiller CAPE and VIX feed published rules; everything else is information only. No rulebook version change (still v2.2).
- **Why:** Plain-language macro context for learners without adding new trading rules, including honest limits of long historical percentiles.
- **Proposed by:** AI agent
- **Requested by:** Sebastian Gedda (2026-12-12)
- **Effective:** 2026-12-12
- **Affects past results?** No
- **Commit:** (set on merge)
