import { test } from "node:test";
import assert from "node:assert/strict";
import { fetchEcbFx, priceToSek } from "../functions/lib/fetch-ecb-fx.mjs";
import { buildLiveEstimate } from "../functions/lib/live-estimate.mjs";
import { buildLiveQuotesPayload } from "../functions/lib/build-response.mjs";
import { ingestXetraNdjson, upsertXetraTrade } from "../functions/lib/fetch-xetra-delayed.mjs";
import { onRequestGet } from "../functions/api/live-quotes.js";

const SAMPLE_XML = `<?xml version="1.0" encoding="UTF-8"?>
<gesmes:Envelope><Cube><Cube time='2026-12-16'>
<Cube currency='USD' rate='1.0704'/>
<Cube currency='SEK' rate='11.3685'/>
</Cube></Cube></gesmes:Envelope>`;

const SAMPLE_INPUTS = {
  snapshot_date: "2026-12-09",
  cumulative_contributions_sek: 1_000_000,
  official_nav_sek: 999000,
  official_portfolio_twr_pct: -0.08,
  official_benchmark_twr_pct: -0.1,
  official_excess_return_pp: 0.02,
  positions: [
    {
      instrument_id: "CSPX",
      isin: "IE00B5BMR087",
      units: 10,
      currency: "EUR",
      permitted_live_delayed: true,
      pinned_high_52w: 800,
      trigger_pct: 10,
    },
    {
      instrument_id: "BTCW",
      isin: "GB00BJYDH287",
      units: 1,
      currency: "USD",
      permitted_live_delayed: false,
      venue: "xlon",
    },
  ],
  benchmark: {
    isin: "IE00B6R52259",
    units: 100,
    currency: "EUR",
  },
};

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

test("xetra upsert keeps latest trade time per ISIN", () => {
  const want = new Set(["IE00B5BMR087"]);
  const out = new Map();
  const early = {
    instrumentIdentificationCode: "IE00B5BMR087",
    price: 100,
    priceCurrency: "EUR",
    tradingDateAndTime: "2026-12-18T07:00:00Z",
  };
  const late = {
    instrumentIdentificationCode: "IE00B5BMR087",
    price: 105,
    priceCurrency: "EUR",
    tradingDateAndTime: "2026-12-18T16:30:00Z",
  };
  upsertXetraTrade(out, want, early);
  upsertXetraTrade(out, want, late);
  ingestXetraNdjson(
    `${JSON.stringify(late)}\n${JSON.stringify(early)}`,
    want,
    out,
  );
  assert.equal(out.get("IE00B5BMR087").price, 105);
  assert.equal(out.get("IE00B5BMR087").trade_time, "2026-12-18T16:30:00Z");
});

test("live estimate excludes non-permitted and missing delayed", () => {
  const live = new Map([
    [
      "IE00B5BMR087",
      { price: 700, currency: "EUR", trade_time: "2026-12-18T16:00:00Z", source: "db_xetra" },
    ],
  ]);
  const fx = { EUR_USD: 1.07, EUR_SEK: 11.24, as_of: "2026-12-18" };
  const est = buildLiveEstimate(SAMPLE_INPUTS, live, fx);
  assert.equal(est.included_count, 1);
  assert.equal(est.excluded_count, 1);
  assert.equal(est.excluded[0].instrument_id, "BTCW");
  assert.equal(est.holdings[0].status, "live_delayed");
  assert.ok(!est.holdings[0].ledger_fallback_date);
});

test("buildLiveQuotesPayload fails closed without FX", async () => {
  const inputs = { positions: [], benchmark: null, cumulative_contributions_sek: 1e6 };
  const payload = await buildLiveQuotesPayload(inputs, async () => ({ ok: false }));
  assert.equal(payload.status, "unavailable");
});

test("onRequestGet loads inputs via env.ASSETS.fetch", async () => {
  const fakeCache = {
    store: null,
    async match() {
      return null;
    },
    async put(_req, res) {
      this.store = res;
    },
  };
  globalThis.caches = { default: fakeCache };

  const upstreamFetch = async (url) => {
    if (String(url).includes("eurofxref")) {
      return { ok: true, text: async () => SAMPLE_XML };
    }
    if (String(url).includes("DETR-posttrade")) {
      return {
        ok: true,
        json: async () => ({ CurrentFiles: [] }),
      };
    }
    throw new Error(`unexpected fetch ${url}`);
  };

  const context = {
    request: new Request("https://example.com/api/live-quotes"),
    env: {
      ASSETS: {
        fetch: async (url) => ({
          ok: true,
          json: async () => SAMPLE_INPUTS,
        }),
      },
    },
    waitUntil(p) {
      return p;
    },
  };

  const res = await onRequestGet(context);
  assert.equal(res.status, 200);
  const body = await res.json();
  assert.notEqual(body.status, "unavailable");
  assert.equal(body.reason, undefined);
});