/** Site glossary: plain labels with optional technical detail. Linked from /glossary/ and Jargon. */

export type GlossaryEntry = {
  id: string;
  term: string;
  short: string;
  detail?: string;
};

export const GLOSSARY: GlossaryEntry[] = [
  { id: "drawdown", term: "Drawdown", short: "How far prices or portfolio value have fallen from a recent high.", detail: "Often measured peak-to-trough on portfolio NAV or from a 52-week high on an ETF." },
  { id: "tranche", term: "Tranche", short: "One step of a staged buy — not the full amount at once.", detail: "Open Portfolio uses up to three drop tranches (T1–T3) plus separate fear and dial buys." },
  { id: "trend-filter", term: "Trend filter (variant B)", short: "Some buys wait until price is back above its long-term average.", detail: "Tranches 2–3 and the VIX fear tranche require price above the 200-day moving average; T1 does not." },
  { id: "200-day-average", term: "200-day moving average", short: "Average closing price over the last 200 trading days — a simple long-term trend line.", detail: "Used in rulebook v2.2 variant B and in crash-lab charts." },
  { id: "cape", term: "Shiller CAPE", short: "A slow measure of how expensive US stocks are vs ten years of real earnings.", detail: "Cyclically adjusted price/earnings from Robert Shiller’s published series; feeds the valuation dial (§5)." },
  { id: "vix", term: "VIX", short: "A market fear gauge from option prices — higher means investors expect bigger near-term swings.", detail: "Cboe Volatility Index (FRED VIXCLS); feeds the fear tranche at set closing levels (§4a)." },
  { id: "rebalancing", term: "Rebalancing", short: "Trimming what went up and topping up what lagged to keep risk in balance.", detail: "Quarterly basket rebalancing uses winners’ proceeds only (§7); monthly cash may top laggards from reserve." },
  { id: "benchmark", term: "Benchmark", short: "The simple comparison portfolio we measure against.", detail: "iShares MSCI ACWI UCITS ETF (Acc), same monthly SEK contributions as Open Portfolio." },
  { id: "etf", term: "ETF", short: "An exchange-traded fund — a listed basket of stocks or bonds in one ticker.", detail: "Open Portfolio holds UCITS ETFs plus listed gold and Bitcoin products." },
  { id: "volatility", term: "Volatility", short: "How much prices tend to move up and down.", detail: "Drop triggers scale with recent volatility so calm markets need a smaller % fall to fire." },
  { id: "twr", term: "TWR", short: "Time-weighted return — how the strategy performed if you ignore when cash was added.", detail: "Chain of daily returns; comparable to the benchmark with identical contribution dates." },
  { id: "xirr", term: "XIRR", short: "Money-weighted return — the annualised return that matches your deposits and ending value.", detail: "Internal rate of return on cash flows; reflects investor timing of contributions." },
  { id: "valuation-dial", term: "Valuation dial", short: "How much of the portfolio stays in stocks vs cash-like reserve, based on regional expensiveness.", detail: "Invested share roughly 50–95% from CAPE and RAIM-style percentiles per region (§5)." },
  { id: "overflow", term: "Overflow sleeve", short: "Extra small-cap funds when the cash reserve is full and regions still look cheap.", detail: "XEON capped at 20%; excess to ZPRV, AVWS, ZPRX per rulebook §6." },
  { id: "drop-trigger", term: "Drop trigger", short: "How far an ETF must fall from its 52-week high before a buy step fires.", detail: "Base drop scaled by recent volatility (rulebook §4)." },
  { id: "fear-tranche", term: "Fear tranche", short: "An extra small buy when the VIX panic index hits high closing levels.", detail: "Thresholds 28, 35, 45 (§4a); variant B may wait for price above 200-day average." },
  {
    id: "rule-stance",
    term: "Rule stance",
    short: "A −100…+100 dial on the Markets home page showing how much our v2.2 rules currently lean toward staged buying vs trims — for this fictional portfolio only.",
    detail:
      "Computed at site build from pinned volatility triggers, VIX, snapshot weights/caps, and the invested-share dial target. Labels run Taking profit → Trimming → Holding → Buying → Buying hard. It is descriptive state, not investment advice; formula is in the home page “How this is calculated” block and matches engine/rule_stance_build.py.",
  },
  { id: "reserve", term: "Reserve (XEON)", short: "Cash-like sleeve that holds dry powder until a rule says to buy.", detail: "Target up to 20% of NAV; monthly contributions park here first (§6, §6a)." },
  { id: "ucits", term: "UCITS", short: "EU retail fund rules — the funds we use are UCITS ETFs for diversification and liquidity.", detail: "No single stocks; exchange-traded funds only (§2)." },
];

const BY_ID = Object.fromEntries(GLOSSARY.map((e) => [e.id, e]));
const BY_TERM = Object.fromEntries(GLOSSARY.map((e) => [e.term.toLowerCase(), e]));
const ALIASES: Record<string, string> = {
  twr: "twr",
  xirr: "xirr",
  tranche: "tranche",
  "drawdown trigger": "drop-trigger",
  "valuation dial": "valuation-dial",
  vix: "vix",
  cape: "cape",
  "shiller cape": "cape",
};

export function glossaryEntry(termOrId: string): GlossaryEntry | undefined {
  const k = termOrId.toLowerCase().trim();
  if (BY_ID[k]) return BY_ID[k];
  if (ALIASES[k]) return BY_ID[ALIASES[k]];
  return BY_TERM[k];
}

export function glossaryHref(termOrId: string): string {
  const e = glossaryEntry(termOrId);
  return e ? `/glossary/#${e.id}` : "/glossary/";
}

export function glossaryTip(term: string, legacy: Record<string, string> = {}): string {
  const e = glossaryEntry(term);
  if (e) return e.short;
  return legacy[term] ?? "";
}