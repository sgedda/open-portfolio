import {
  INDICATOR_BAND_DIRECTION,
  MARKET_SECTIONS,
  formatPercentileOrdinal,
  resolveMarketBand,
} from "../src/lib/market_dashboard.ts";

const t10 = resolveMarketBand("t10y3m_spread", "high");
if (t10.label.includes("Stressed") || t10.tone === "high") {
  console.error("t10y3m high spread should be steep/calm, got", t10);
  process.exit(1);
}
if (!t10.label.includes("Steep")) {
  console.error("expected Steep label", t10);
  process.exit(1);
}

const vix = resolveMarketBand("vix", "high");
if (vix.tone !== "high" || !vix.label.includes("Stressed")) {
  console.error("vix high should be stressed", vix);
  process.exit(1);
}

const ces = resolveMarketBand("cape_earnings_yield_spread", "low");
if (ces.tone !== "high") {
  console.error("narrow earnings yield spread should be warning tone, got", ces);
  process.exit(1);
}
if (!ces.label.toLowerCase().includes("narrow")) {
  console.error("expected narrow label", ces);
  process.exit(1);
}

const cesWide = resolveMarketBand("cape_earnings_yield_spread", "high");
if (cesWide.tone !== "low") {
  console.error("wide spread should be calm/cheap tone", cesWide);
  process.exit(1);
}

for (const section of MARKET_SECTIONS) {
  for (const id of section.indicatorIds) {
    if (!INDICATOR_BAND_DIRECTION[id]) {
      console.error("missing band direction for", id);
      process.exit(1);
    }
  }
}

if (formatPercentileOrdinal(0) !== "Lowest in its history window") {
  console.error("0th percentile wording wrong");
  process.exit(1);
}
if (formatPercentileOrdinal(100) !== "Highest in its history window") {
  console.error("100th percentile wording wrong");
  process.exit(1);
}