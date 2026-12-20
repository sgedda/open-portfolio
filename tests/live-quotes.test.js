import { test } from "node:test";
import assert from "node:assert/strict";
import { fetchEcbFx, priceToSek } from "../functions/lib/fetch-ecb-fx.mjs";
import { buildLiveEstimate } from "../functions/lib/live-estimate.mjs";
import { buildLiveQuotesPayload } from "../functions/lib/build-response.mjs";
import {
  ingestXetraNdjson,
  upsertXetraTrade,
  parseMinuteFileMeta,
  isXetraTradingMinute,
  fetchXetraLastPrices,
} from "../functions/lib/fetch-xetra-delayed.mjs";
import { createSubrequestCounter } from "../functions/lib/subrequest-fetch.mjs";
import { WORKER_SUBREQUEST_LIMIT } from "../functions/lib/constants.mjs";
import { decompressGzipBuffer } from "../functions/lib/gzip-multimember.mjs";
import zlib from "node:zlib";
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

const DB_STORAGE = "https://storage.test/detr.gz";

/** Mock Deutsche Börse download API 301 → storage (manual redirect flow). */
function dbGzipHopResponses(gz, storageStatus = 200, storageXml = null) {
  return async (url) => {
    const u = String(url);
    if (u.includes("/api/download/")) {
      return {
        status: 301,
        ok: false,
        headers: {
          get: (n) => (String(n).toLowerCase() === "location" ? DB_STORAGE : null),
        },
        arrayBuffer: async () => new ArrayBuffer(0),
      };
    }
    if (u === DB_STORAGE || u.startsWith("https://storage.test/")) {
      const ok = storageStatus >= 200 && storageStatus < 300;
      return {
        ok,
        status: storageStatus,
        text: async () =>
          storageXml ??
          (storageStatus === 400
            ? '<?xml version="1.0" encoding="UTF-8"?><Error><Code>ExpiredToken</Code></Error>'
            : ""),
        arrayBuffer: async () =>
          gz.buffer.slice(gz.byteOffset, gz.byteOffset + gz.byteLength),
      };
    }
    return null;
  };
}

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

test("multi-member gzip decompress concatenates all members", async () => {
  const row = JSON.stringify({
    instrumentIdentificationCode: "IE00B5BMR087",
    price: 1,
    priceCurrency: "EUR",
    tradingDateAndTime: "2026-12-18T16:00:00Z",
  });
  const a = zlib.gzipSync(`${row}\n`);
  const b = zlib.gzipSync('{"instrumentIdentificationCode":"X","price":2,"priceCurrency":"EUR","tradingDateAndTime":"2026-12-18T16:01:00Z"}\n');
  const text = await decompressGzipBuffer(Buffer.concat([a, b]));
  assert.match(text, /IE00B5BMR087/);
  assert.match(text, /"X"/);
});

test("minute file filter skips post-close buckets", () => {
  const late = parseMinuteFileMeta("DETR-posttrade-2026-12-18T22_00.json.gz");
  const close = parseMinuteFileMeta("DETR-posttrade-2026-12-18T16_30.json.gz");
  assert.ok(!isXetraTradingMinute(late));
  assert.ok(isXetraTradingMinute(close));
});

test("buildLiveQuotesPayload unavailable when no delayed trades", async () => {
  const fetchImpl = async (url) => {
    const u = String(url);
    if (u.includes("eurofxref")) return { ok: true, text: async () => SAMPLE_XML };
    if (u.includes("DETR-posttrade") && !u.includes("download")) {
      return { ok: true, json: async () => ({ CurrentFiles: [] }) };
    }
    return { ok: false };
  };
  const payload = await buildLiveQuotesPayload(SAMPLE_INPUTS, fetchImpl);
  assert.equal(payload.status, "unavailable");
  assert.match(payload.reason, /Deutsche Börse delayed feed/);
});

test("xetra fetch stops within subrequest budget when ISINs resolve early", async () => {
  const isin = "IE00B5BMR087";
  const row = (min) =>
    JSON.stringify({
      instrumentIdentificationCode: isin,
      price: 100,
      priceCurrency: "EUR",
      tradingDateAndTime: `2026-12-18T16:${String(min).padStart(2, "0")}:00Z`,
    });
  const gz = zlib.gzipSync(`${row(30)}\n`);
  let downloads = 0;
  const files = [
    "DETR-posttrade-daily-2026-12-18.json.gz",
    ...Array.from({ length: 40 }, (_, i) => {
      const m = 35 - i;
      return `DETR-posttrade-2026-12-18T16_${String(m).padStart(2, "0")}.json.gz`;
    }),
  ];
  const counter = createSubrequestCounter(async (url) => {
    const u = String(url);
    if (u.includes("DETR-posttrade") && !u.includes("download")) {
      return { ok: true, json: async () => ({ CurrentFiles: files }) };
    }
  const hop = dbGzipHopResponses(gz);
    const hit = await hop(url);
    if (hit) {
      if (u.includes("/api/download/")) downloads += 1;
      return hit;
    }
    return { ok: false };
  });
  const out = await fetchXetraLastPrices([isin], counter, counter);
  assert.ok(out.prices.has(isin));
  assert.ok(counter.getCount() <= WORKER_SUBREQUEST_LIMIT);
  assert.ok(downloads <= 37, `expected early stop, got ${downloads} minute downloads`);
});

test("onRequestGet caches only successful payloads under versioned cache key", async () => {
  let cachedKey = "";
  const fakeCache = {
    async match(req) {
      cachedKey = req.url;
      return null;
    },
    async put(req) {
      cachedKey = req.url;
    },
  };
  globalThis.caches = { default: fakeCache };

  const context = {
    request: new Request("https://example.com/api/live-quotes?check=1"),
    env: {
      ASSETS: {
        fetch: async () => ({
          ok: true,
          headers: {
            get: (n) =>
              String(n).toLowerCase() === "content-type" ? "application/json" : null,
          },
          json: async () => SAMPLE_INPUTS,
        }),
      },
    },
    waitUntil(p) {
      return p;
    },
  };

  const minuteRows = [
    {
      instrumentIdentificationCode: "IE00B5BMR087",
      price: 700,
      priceCurrency: "EUR",
      tradingDateAndTime: "2026-12-18T16:30:00Z",
    },
    {
      instrumentIdentificationCode: "IE00B6R52259",
      price: 108,
      priceCurrency: "EUR",
      tradingDateAndTime: "2026-12-18T16:30:00Z",
    },
  ];
  const gzMinute = zlib.gzipSync(`${minuteRows.map((r) => JSON.stringify(r)).join("\n")}\n`);
  globalThis.fetch = async (url) => {
    const u = String(url);
    if (u.includes("eurofxref")) return { ok: true, text: async () => SAMPLE_XML };
    if (u.includes("DETR-posttrade") && !u.includes("download")) {
      return {
        ok: true,
        json: async () => ({
          CurrentFiles: [
            "DETR-posttrade-daily-2026-12-18.json.gz",
            "DETR-posttrade-2026-12-18T16_30.json.gz",
          ],
        }),
      };
    }
    const hop = dbGzipHopResponses(gzMinute);
    const hit = await hop(url);
    if (hit) return hit;
    throw new Error(u);
  };
  const res = await onRequestGet(context);
  assert.equal(res.status, 200);
  assert.match(cachedKey, /__cache_v=/);
});

test("fetchDbGzip retries 429 on download API", async () => {
  const { fetchDbGzipFile } = await import("../functions/lib/fetch-db-gzip.mjs");
  const gz = zlib.gzipSync('{"x":1}\n');
  let apiCalls = 0;
  const buf = await fetchDbGzipFile(
    "DETR-posttrade-2026-12-18T16_30.json.gz",
    "https://example.test/download/",
    async (url) => {
      const u = String(url);
      if (u.includes("download/")) {
        apiCalls += 1;
        if (apiCalls === 1) return { status: 429, ok: false };
        return {
          status: 301,
          ok: false,
          headers: {
            get: (n) => (String(n).toLowerCase() === "location" ? DB_STORAGE : null),
          },
          arrayBuffer: async () => new ArrayBuffer(0),
        };
      }
      if (u === DB_STORAGE) {
        return {
          ok: true,
          status: 200,
          arrayBuffer: async () => gz.buffer.slice(gz.byteOffset, gz.byteOffset + gz.byteLength),
        };
      }
      throw new Error(u);
    },
  );
  assert.ok(buf.ok);
  assert.ok(apiCalls >= 2);
});

test("fetchDbGzip retries immediately on GCS ExpiredToken", async () => {
  const { fetchDbGzipFile } = await import("../functions/lib/fetch-db-gzip.mjs");
  const gz = zlib.gzipSync('{"x":1}\n');
  let storageHits = 0;
  const buf = await fetchDbGzipFile(
    "DETR-posttrade-2026-12-18T16_30.json.gz",
    "https://mfs.test/api/download/",
    async (url) => {
      const u = String(url);
      if (u.includes("/api/download/")) {
        return {
          status: 301,
          ok: false,
          headers: {
            get: (n) => (String(n).toLowerCase() === "location" ? DB_STORAGE : null),
          },
          arrayBuffer: async () => new ArrayBuffer(0),
        };
      }
      if (u === DB_STORAGE) {
        storageHits += 1;
        if (storageHits === 1) {
          return {
            ok: false,
            status: 400,
            text: async () =>
              '<?xml version="1.0"?><Error><Code>ExpiredToken</Code></Error>',
          };
        }
        return {
          ok: true,
          status: 200,
          arrayBuffer: async () => gz.buffer.slice(gz.byteOffset, gz.byteOffset + gz.byteLength),
        };
      }
      throw new Error(u);
    },
  );
  assert.ok(buf.ok);
  assert.equal(storageHits, 2);
  assert.equal(buf.hops.at(-1)?.storage_error_code, undefined);
});

test("incomplete xetra coverage returns unavailable not partial nav", async () => {
  const fetchImpl = async (url) => {
    const u = String(url);
    if (u.includes("eurofxref")) return { ok: true, text: async () => SAMPLE_XML };
    if (u.includes("DETR-posttrade") && !u.includes("download")) {
      return {
        ok: true,
        json: async () => ({
          CurrentFiles: ["DETR-posttrade-2026-12-18T16_30.json.gz"],
        }),
      };
    }
    const hopFn = dbGzipHopResponses(zlib.gzipSync("x"), 400);
    const hit = await hopFn(url);
    if (hit) return hit;
    return { ok: false };
  };
  const payload = await buildLiveQuotesPayload(SAMPLE_INPUTS, fetchImpl);
  assert.equal(payload.status, "unavailable");
  assert.match(payload.reason, /incomplete|failed/i);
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

  const context = {
    request: new Request("https://example.com/api/live-quotes"),
    env: {
      ASSETS: {
        fetch: async (url) => ({
          ok: true,
          headers: {
            get: (n) =>
              String(n).toLowerCase() === "content-type" ? "application/json" : null,
          },
          json: async () => SAMPLE_INPUTS,
        }),
      },
    },
    waitUntil(p) {
      return p;
    },
  };

  const minuteRows = [
    {
      instrumentIdentificationCode: "IE00B5BMR087",
      price: 700,
      priceCurrency: "EUR",
      tradingDateAndTime: "2026-12-18T16:30:00Z",
    },
    {
      instrumentIdentificationCode: "IE00B6R52259",
      price: 108,
      priceCurrency: "EUR",
      tradingDateAndTime: "2026-12-18T16:30:00Z",
    },
  ];
  const gzMinute = zlib.gzipSync(`${minuteRows.map((r) => JSON.stringify(r)).join("\n")}\n`);

  const upstreamFetch = async (url) => {
    const u = String(url);
    if (u.includes("eurofxref")) return { ok: true, text: async () => SAMPLE_XML };
    if (u.includes("DETR-posttrade") && !u.includes("download")) {
      return {
        ok: true,
        json: async () => ({
          CurrentFiles: [
            "DETR-posttrade-daily-2026-12-18.json.gz",
            "DETR-posttrade-2026-12-18T16_30.json.gz",
          ],
        }),
      };
    }
    const hop = dbGzipHopResponses(gzMinute);
    const hit = await hop(url);
    if (hit) return hit;
    throw new Error(`unexpected ${url}`);
  };

  const prevFetch = globalThis.fetch;
  globalThis.fetch = upstreamFetch;
  let res;
  try {
    res = await onRequestGet(context);
  } finally {
    globalThis.fetch = prevFetch;
  }
  assert.equal(res.status, 200);
  const body = await res.json();
  assert.notEqual(body.status, "unavailable");
  assert.ok(body.estimate?.included_count > 0);
});