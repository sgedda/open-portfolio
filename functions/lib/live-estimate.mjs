import { priceToSek } from "./fetch-ecb-fx.mjs";

/**
 * @param {object} inputs — live_quote_inputs.json
 * @param {Map<string, object>} liveByIsin
 * @param {{ EUR_USD: number, EUR_SEK: number }} fx
 */
export function buildLiveEstimate(inputs, liveByIsin, fx) {
  const holdings = [];
  let navSek = 0;

  const allRows = [...(inputs.positions || []), inputs.benchmark].filter(Boolean);

  for (const row of inputs.positions || []) {
    const live = liveByIsin.get(row.isin);
    const usedLive = Boolean(live?.price);
    const price = usedLive ? live.price : row.ledger_price;
    const currency = usedLive ? live.currency : row.currency;
    const priceSek = priceToSek(price, currency, fx);
    const valueSek = priceSek != null ? row.units * priceSek : 0;
    navSek += valueSek;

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
      status: usedLive ? "live_delayed" : "ledger_fallback",
      price,
      currency,
      price_sek: priceSek,
      value_sek: valueSek,
      price_time: usedLive ? live.trade_time : row.ledger_price_date,
      price_source: usedLive ? live.source : row.ledger_price_source,
      drawdown_from_pinned_high_pct: drawdown_pct != null ? round(drawdown_pct, 1) : null,
      trigger_pct: row.trigger_pct != null ? round(row.trigger_pct, 1) : null,
      distance_to_trigger_pct:
        distance_to_trigger_pct != null ? round(distance_to_trigger_pct, 1) : null,
      ledger_fallback_date: usedLive ? null : row.ledger_price_date,
    });
  }

  const bench = inputs.benchmark;
  let benchNavSek = 0;
  let benchLive = false;
  if (bench) {
    const live = liveByIsin.get(bench.isin);
    benchLive = Boolean(live?.price);
    const price = benchLive ? live.price : bench.ledger_price;
    const currency = benchLive ? live.currency : bench.currency;
    const psek = priceToSek(price, currency, fx);
    if (psek != null) benchNavSek = bench.units * psek;
  }

  const contrib = inputs.cumulative_contributions_sek || 1_000_000;
  const portTwr = contrib > 0 ? (navSek / contrib - 1) * 100 : null;
  const benchTwr = contrib > 0 ? (benchNavSek / contrib - 1) * 100 : null;
  const excess =
    portTwr != null && benchTwr != null ? round(portTwr - benchTwr, 2) : null;

  return {
    nav_sek: round(navSek, 2),
    portfolio_return_pct: portTwr != null ? round(portTwr, 2) : null,
    benchmark_return_pct: benchTwr != null ? round(benchTwr, 2) : null,
    excess_return_pp: excess,
    benchmark_value_sek: round(benchNavSek, 2),
    benchmark_live: benchLive,
    holdings,
  };
}

function round(n, d) {
  const f = 10 ** d;
  return Math.round(n * f) / f;
}