import { priceToSek } from "./fetch-ecb-fx.mjs";

function isPermittedLive(row) {
  return row.permitted_live_delayed !== false;
}

/**
 * @param {object} inputs — live_quote_inputs.json
 * @param {Map<string, object>} liveByIsin — only Deutsche Börse delayed
 * @param {{ EUR_USD: number, EUR_SEK: number, as_of: string }} fx
 */
export function buildLiveEstimate(inputs, liveByIsin, fx) {
  const holdings = [];
  const excluded = [];
  let navIncludedSek = 0;
  let latestTradeTime = "";

  for (const row of inputs.positions || []) {
    if (!isPermittedLive(row)) {
      excluded.push({
        instrument_id: row.instrument_id,
        reason: "no_permitted_delayed_source",
        note: "No exchange delayed feed we may republish on this site (e.g. LSE listings).",
      });
      continue;
    }

    const live = liveByIsin.get(row.isin);
    if (!live?.price) {
      excluded.push({
        instrument_id: row.instrument_id,
        reason: "no_delayed_trade",
        note: "No qualifying Xetra delayed trade in the latest files.",
      });
      continue;
    }

    const price = live.price;
    const currency = live.currency;
    const priceSek = priceToSek(price, currency, fx);
    if (priceSek == null) {
      excluded.push({
        instrument_id: row.instrument_id,
        reason: "fx_conversion_failed",
      });
      continue;
    }

    const valueSek = row.units * priceSek;
    navIncludedSek += valueSek;
    if (live.trade_time && live.trade_time > latestTradeTime) {
      latestTradeTime = live.trade_time;
    }

    let drawdown_pct = null;
    let distance_to_trigger_pct = null;
    if (row.pinned_high_52w && price > 0) {
      drawdown_pct = ((row.pinned_high_52w - price) / row.pinned_high_52w) * 100;
      if (row.trigger_pct != null) {
        distance_to_trigger_pct = row.trigger_pct - drawdown_pct;
      }
    }

    holdings.push({
      instrument_id: row.instrument_id,
      status: "live_delayed",
      price,
      currency,
      price_sek: priceSek,
      value_sek: valueSek,
      price_time: live.trade_time,
      price_source: live.source || "db_xetra",
      drawdown_from_pinned_high_pct: drawdown_pct != null ? round(drawdown_pct, 1) : null,
      trigger_pct: row.trigger_pct != null ? round(row.trigger_pct, 1) : null,
      distance_to_trigger_pct:
        distance_to_trigger_pct != null ? round(distance_to_trigger_pct, 1) : null,
    });
  }

  const bench = inputs.benchmark;
  let benchNavSek = null;
  let benchLive = false;
  let benchTradeTime = "";
  if (bench?.isin) {
    const live = liveByIsin.get(bench.isin);
    if (live?.price) {
      benchLive = true;
      const psek = priceToSek(live.price, live.currency || "EUR", fx);
      if (psek != null) benchNavSek = bench.units * psek;
      benchTradeTime = live.trade_time || "";
      if (benchTradeTime > latestTradeTime) latestTradeTime = benchTradeTime;
    }
  }

  const contrib = inputs.cumulative_contributions_sek || 1_000_000;
  const partialOnly = excluded.length > 0;
  const portTwr =
    partialOnly || contrib <= 0
      ? null
      : round((navIncludedSek / contrib - 1) * 100, 2);
  const benchTwr =
    benchNavSek != null && contrib > 0 ? round((benchNavSek / contrib - 1) * 100, 2) : null;
  const excess =
    portTwr != null && benchTwr != null ? round(portTwr - benchTwr, 2) : null;

  return {
    partial_coverage: partialOnly,
    included_count: holdings.length,
    excluded_count: excluded.length,
    excluded,
    nav_sek: round(navIncludedSek, 2),
    portfolio_return_pct: portTwr,
    benchmark_return_pct: benchTwr,
    excess_return_pp: excess,
    benchmark_value_sek: benchNavSek != null ? round(benchNavSek, 2) : null,
    benchmark_live: benchLive,
    latest_trade_time_utc: latestTradeTime || null,
    benchmark_trade_time_utc: benchTradeTime || null,
    holdings,
    fx_disclosure:
      "USD and other non-EUR listing currencies are converted to SEK using SEK per EUR and USD per EUR from the ECB daily reference rates, then combined (modified ECB data — see ECB condition 3).",
  };
}

function round(n, d) {
  const f = 10 ** d;
  return Math.round(n * f) / f;
}