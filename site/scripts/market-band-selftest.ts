import { resolveMarketBand } from "../src/lib/market_dashboard.ts";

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