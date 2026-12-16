import { test } from "node:test";
import assert from "node:assert/strict";
import { fetchEcbFx, priceToSek } from "../functions/lib/fetch-ecb-fx.mjs";
import { buildLiveEstimate } from "../functions/lib/live-estimate.mjs";
import { buildLiveQuotesPayload } from "../functions/lib/build-response.mjs";

const SAMPLE_XML = `<?xml version="1.0" encoding="UTF-8"?>
<gesmes:Envelope><Cube><Cube time='2026-12-16'>
<Cube currency='USD' rate='1.0704'/>
<Cube currency='SEK' rate='11.3685'/>
</Cube></Cube></gesmes:Envelope>`;

test("ECB FX parse", async () => {
  const fx = await fetchEcbFx(async () => ({
    ok: true,
    text: async () => SAMPLE_XML,
  }));
  assert.equal(fx.EUR_USD, 1.0704);
  assert.equal(fx.EUR_SEK, 11.3685);
  assert.equal(fx.as_of, "2026-12-16");
  const sek = priceToSek(100, "EUR", fx);
  assert.ok(Math.abs(sek - 1136.85) < 0.01);
});

test("live estimate uses ledger when no live quote", () => {
  const inputs = {
    cumulative_contributions_sek: 1_000_000,
    positions: [
      {
        instrument_id: "CSPX",
        isin: "IE00B5BMR087",
        units: 10,
        currency: "EUR",
        ledger_price: 700,
        ledger_price_date: "2026-12-09",
        ledger_price_source: "ledger",
        pinned_high_52w: 800,
        trigger_pct: 10,
      },
    ],
    benchmark: {
      isin: "IE00B6R52259",
      units: 100,
      currency: "EUR",
      ledger_price: 100,
    },
  };
  const live = new Map();
  const fx = { EUR_USD: 1.07, EUR_SEK: 11.24 };
  const est = buildLiveEstimate(inputs, live, fx);
  assert.equal(est.holdings[0].status, "ledger_fallback");
  assert.ok(est.nav_sek > 0);
});

test("buildLiveQuotesPayload fails closed without FX", async () => {
  const inputs = { positions: [], benchmark: null, cumulative_contributions_sek: 1e6 };
  const payload = await buildLiveQuotesPayload(inputs, async () => ({ ok: false }));
  assert.equal(payload.status, "unavailable");
});