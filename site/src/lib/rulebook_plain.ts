/** Plain-language “In short” boxes for rulebook sections. Official rulebook text is never modified here. */

export const RULEBOOK_IN_SHORT: Record<string, string> = {
  "goal-and-how-we-keep-score":
    "We try to beat a global stock ETF over a full cycle using clear rules, report results honestly, and compare to the same benchmark with the same monthly savings.",
  "what-may--and-may-not--be-held":
    "Only diversified exchange-traded funds and listed gold/Bitcoin products — no single stocks, leverage, shorts, or options.",
  "structure-and-target-weights":
    "The portfolio mixes regional equity, themes (AI, gold, bitcoin, materials), and a cash-like reserve with published target weights that sum to the strategy.",
  "the-drop-buying-rule-buy-big-drops-but-in-steps":
    "When an ETF falls far enough from its recent high, we buy in up to three steps sized by volatility — never all at once.",
  "the-invested-share-dial--per-region-valuation":
    "When regions look expensive vs their own history, we hold more cash and cheap small-cap overflow; when cheap, we stay more fully invested.",
  "the-reserve-and-the-overflow-sleeve":
    "XEON is the parking place for cash up to a cap; beyond that, extra goes to small-cap value funds in the cheapest regions.",
  "monthly-contributions":
    "SEK 10,000 arrives on the first trading day each month into the reserve until a buy signal deploys it.",
  "rebalancing--harvest-volatility-between-volatile-weakly-correlated-assets":
    "Each quarter we sell a slice of winners in a four-fund basket and buy laggards from that cash — we do not sell losers to fund winners.",
  "taking-profits":
    "Large gains in selected themes can trigger partial sells back toward targets so one idea does not dominate.",
  "thesis-checks-and-the-exit-rule":
    "If a theme’s investment case breaks, we exit on a schedule — not on day-to-day noise.",
  "review-cadence":
    "Regular reviews check rules, data, and whether theses still hold; changes only through the public changelog.",
  "paper-trading-assumptions":
    "Trades use documented closes and costs assumptions suitable for teaching — not live execution quality.",
  "what-the-portfolio-does-not-do":
    "No market timing calls, no leverage, no promises — rules are public and fictional.",
  "changes-changelog-and-history":
    "Every rule change is dated and appended; we do not rewrite past ledger entries.",
  "where-the-ideas-come-from":
    "Influences and data sources are named for transparency; following the rules is not endorsing every source.",
  "worked-examples-real-data-closes-of-2026-12-08":
    "Arithmetic examples using real closing prices so you can check the maths — not a forecast.",
  "crash-playbook":
    "A separate narrative for how drop and fear rules behaved in past stress episodes — education, not a guarantee.",
};