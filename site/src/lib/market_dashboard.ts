export type BandTone = "valuation" | "stress" | "generic";

export type MarketSection = {
  id: string;
  title: string;
  intro: string;
  tone: BandTone;
  indicatorIds: string[];
};

export const MARKET_SECTIONS: MarketSection[] = [
  {
    id: "valuation",
    title: "Valuation",
    intro: "How expensive US stocks look versus their own history — slow-moving, not a timing signal.",
    tone: "valuation",
    indicatorIds: ["cape", "sp500_trailing_pe", "cape_earnings_yield_spread"],
  },
  {
    id: "sentiment",
    title: "Sentiment & fear",
    intro: "Volatility and our composite fear/greed gauge — context only; only VIX feeds trading rules.",
    tone: "stress",
    indicatorIds: ["vix"],
  },
  {
    id: "economy",
    title: "Economy & recession risk",
    intro: "Labour and growth-watch indicators — descriptive, not forecasts.",
    tone: "generic",
    indicatorIds: ["sahm", "us_unemployment", "jobless_claims"],
  },
  {
    id: "credit",
    title: "Credit & rates",
    intro: "Borrowing costs, curve shape, and financial conditions.",
    tone: "stress",
    indicatorIds: ["baa_spread", "yield_curve", "t10y3m_spread", "nfci"],
  },
  {
    id: "money",
    title: "Money & inflation",
    intro: "Prices and policy rates in the data we pin from FRED.",
    tone: "generic",
    indicatorIds: ["us_cpi_yoy", "fed_funds", "us10y"],
  },
  {
    id: "hedges",
    title: "Hedges (gold & Bitcoin)",
    intro: "Portfolio sleeves — shown here as market series, not buy/sell signals.",
    tone: "generic",
    indicatorIds: ["gold", "bitcoin", "brent_oil"],
  },
];

export function bandLabel(state: string | undefined, tone: BandTone): string {
  const s = state || "typical";
  if (tone === "valuation") {
    return (
      { low: "Cheap vs history", typical: "Typical vs history", high: "Expensive vs history" }[s] ||
      "Typical vs history"
    );
  }
  if (tone === "stress") {
    return (
      { low: "Calm vs history", typical: "Typical vs history", high: "Stressed vs history" }[s] ||
      "Typical vs history"
    );
  }
  return (
    { low: "Low vs history", typical: "Typical vs history", high: "High vs history" }[s] ||
    "Typical vs history"
  );
}

export function sparklinePoints(
  homeSparklines: Record<string, Record<string, { date: string; value: number }[]>> | undefined,
  id: string,
  prefer: "5y" | "1y" = "5y"
): { date: string; value: number }[] {
  const box = homeSparklines?.[id];
  if (!box) return [];
  return box[prefer] || box["1y"] || box["5y"] || [];
}