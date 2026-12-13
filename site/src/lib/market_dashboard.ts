import { formatOrdinal } from "./ordinal";

export type BandDirection =
  | "valuation"
  | "high_stress"
  | "low_stress"
  | "inverse_valuation"
  | "neutral";

export type BadgeTone = "low" | "typical" | "high";

export type MarketSection = {
  id: string;
  title: string;
  intro: string;
  indicatorIds: string[];
};

export const MARKET_SECTIONS: MarketSection[] = [
  {
    id: "valuation",
    title: "Valuation",
    intro: "How expensive US stocks look versus their own history — slow-moving, not a timing signal.",
    indicatorIds: ["cape", "sp500_trailing_pe", "cape_earnings_yield_spread"],
  },
  {
    id: "sentiment",
    title: "Sentiment & fear",
    intro: "Volatility and our composite fear/greed gauge — context only; only VIX feeds trading rules.",
    indicatorIds: ["vix"],
  },
  {
    id: "economy",
    title: "Economy & recession risk",
    intro: "Labour, growth-watch indicators, and energy prices — descriptive, not forecasts.",
    indicatorIds: ["sahm", "us_unemployment", "jobless_claims", "brent_oil"],
  },
  {
    id: "credit",
    title: "Credit & rates",
    intro: "Borrowing costs, curve shape, and financial conditions.",
    indicatorIds: ["baa_spread", "yield_curve", "t10y3m_spread", "nfci"],
  },
  {
    id: "money",
    title: "Money & inflation",
    intro: "Prices and policy rates in the data we pin from FRED.",
    indicatorIds: ["us_cpi_yoy", "fed_funds", "us10y"],
  },
  {
    id: "hedges",
    title: "Hedges (gold & Bitcoin)",
    intro: "Portfolio sleeves — shown here as market series, not buy/sell signals.",
    indicatorIds: ["gold", "bitcoin"],
  },
];

/** How to read percentile/state for each home-card indicator (all 17 series + F&G handled separately). */
export const INDICATOR_BAND_DIRECTION: Record<string, BandDirection> = {
  cape: "valuation",
  sp500_trailing_pe: "valuation",
  cape_earnings_yield_spread: "inverse_valuation",
  vix: "high_stress",
  sahm: "high_stress",
  us_unemployment: "high_stress",
  jobless_claims: "high_stress",
  brent_oil: "neutral",
  baa_spread: "high_stress",
  yield_curve: "low_stress",
  t10y3m_spread: "low_stress",
  nfci: "high_stress",
  us_cpi_yoy: "high_stress",
  fed_funds: "high_stress",
  us10y: "high_stress",
  gold: "neutral",
  bitcoin: "neutral",
};

const LABELS: Record<BandDirection, Record<string, string>> = {
  valuation: {
    low: "Cheap vs history",
    typical: "Typical vs history",
    high: "Expensive vs history",
  },
  inverse_valuation: {
    low: "Narrow vs history (expensive)",
    typical: "Typical vs history",
    high: "Wide vs history (cheaper earnings)",
  },
  high_stress: {
    low: "Calm vs history",
    typical: "Typical vs history",
    high: "Stressed vs history",
  },
  low_stress: {
    low: "Flat or inverted vs history",
    typical: "Typical vs history",
    high: "Steep vs history",
  },
  neutral: {
    low: "Low vs history",
    typical: "Typical vs history",
    high: "High vs history",
  },
};

export function resolveMarketBand(
  indicatorId: string,
  rawState: string | undefined,
): { label: string; tone: BadgeTone } {
  const dir = INDICATOR_BAND_DIRECTION[indicatorId] || "neutral";
  const s = rawState || "typical";
  let tone: BadgeTone =
    s === "low" || s === "high" ? (s as BadgeTone) : "typical";
  if (dir === "low_stress" || dir === "inverse_valuation") {
    if (s === "low") tone = "high";
    else if (s === "high") tone = "low";
  }
  if (dir === "neutral") {
    tone = "typical";
  }
  const label = LABELS[dir][s] || LABELS[dir].typical;
  return { label, tone };
}

export function fearGreedBand(score: number, label: string): { label: string; tone: BadgeTone } {
  if (score <= 24) return { label, tone: "high" };
  if (score <= 44) return { label, tone: "high" };
  if (score >= 75) return { label, tone: "low" };
  if (score >= 55) return { label, tone: "low" };
  return { label, tone: "typical" };
}

export function capeBandTone(percentile: number): BadgeTone {
  if (percentile >= 67) return "high";
  if (percentile <= 33) return "low";
  return "typical";
}

export function formatPercentileValue(pct: number, decimals = 0): string {
  if (decimals > 0) return Number(pct).toFixed(decimals);
  return String(Math.round(pct));
}

export function formatPercentileOrdinal(pct: number, decimals = 0, windowLabel?: string): string {
  const tail = windowLabel ? `percentile of ${windowLabel}` : "percentile vs its history window";
  const v = decimals > 0 ? Number(pct.toFixed(decimals)) : Math.round(pct);
  if (v <= 0) return `Lowest in its history window`;
  if (v >= 100) return `Highest in its history window`;
  if (decimals > 0) return `${v} ${tail}`;
  return `${formatOrdinal(v)} ${tail}`;
}

/** Short percentile for tight badges (e.g. CAPE thermometer). */
export function formatPercentileShort(pct: number, decimals = 0): string {
  const v = decimals > 0 ? Number(pct.toFixed(decimals)) : Math.round(pct);
  if (v <= 0) return "Lowest in window";
  if (v >= 100) return "Highest in window";
  if (decimals > 0) return `${v} percentile`;
  return `${formatOrdinal(v)} percentile`;
}

export function capeValuationWord(tone: BadgeTone): string {
  if (tone === "high") return "Expensive";
  if (tone === "low") return "Cheap";
  return "Typical";
}

/** @deprecated use sparklineForIndicator + loadAllSparklines */
export function sparklinePoints(
  homeSparklines: Record<string, Record<string, { date: string; value: number }[]>> | undefined,
  id: string,
  prefer: "5y" | "1y" = "5y",
): { date: string; value: number }[] {
  const box = homeSparklines?.[id];
  if (!box) return [];
  return box[prefer] || box["1y"] || box["5y"] || [];
}