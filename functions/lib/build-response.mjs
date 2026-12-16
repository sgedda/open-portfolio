import {
  ATTRIBUTION,
  DELAY_MINUTES,
  NO_REDISTRIBUTION_NOTICE,
} from "./constants.mjs";
import { fetchEcbFx } from "./fetch-ecb-fx.mjs";
import { fetchXetraLastPrices } from "./fetch-xetra-delayed.mjs";
import { fetchLsegXlonLastPrices } from "./fetch-lseg-delayed.mjs";
import { buildLiveEstimate } from "./live-estimate.mjs";

/**
 * @param {object} inputs
 * @param {typeof fetch} fetchImpl
 */
export async function buildLiveQuotesPayload(inputs, fetchImpl = fetch) {
  const fetchedAt = new Date().toISOString();

  const fx = await fetchEcbFx(fetchImpl);
  if (!fx) {
    return unavailablePayload(fetchedAt, "FX rates unavailable (ECB feed failed).");
  }

  const xetraIsins = [];
  const xlonIsins = [];
  for (const p of inputs.positions || []) {
    if (p.venue === "xlon") xlonIsins.push(p.isin);
    else xetraIsins.push(p.isin);
  }
  if (inputs.benchmark?.isin) xetraIsins.push(inputs.benchmark.isin);

  const [xetra, xlon] = await Promise.all([
    fetchXetraLastPrices(xetraIsins, fetchImpl),
    fetchLsegXlonLastPrices(xlonIsins, fetchImpl),
  ]);

  /** @type {Map<string, any>} */
  const liveByIsin = new Map();
  for (const [isin, q] of xetra) liveByIsin.set(isin, { ...q, source: "db_xetra" });
  for (const [isin, q] of xlon) liveByIsin.set(isin, { ...q, source: "lseg_xlon" });

  const estimate = buildLiveEstimate(inputs, liveByIsin, fx);
  const anyLive = estimate.holdings.some((h) => h.status === "live_delayed");

  return {
    status: anyLive ? "ok" : "partial",
    fetched_at: fetchedAt,
    delay_minutes: DELAY_MINUTES,
    label:
      "Live estimate (delayed prices, not the official ledger). For learning only — not investment advice.",
    sources: [
      { id: "ecb_fx", name: ATTRIBUTION.ecb, url: "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml" },
      { id: "db_xetra", name: ATTRIBUTION.db, url: "https://www.mds.deutsche-boerse.com/mds-en/real-time-data/Delayed-data" },
      { id: "lseg_xlon", name: ATTRIBUTION.lseg, url: "https://dmd.lseg.com/" },
    ],
    attribution_text: `${ATTRIBUTION.ecb}; ${ATTRIBUTION.db}; ${ATTRIBUTION.lseg}.`,
    no_redistribution_notice: NO_REDISTRIBUTION_NOTICE,
    fx,
    estimate,
    cumulative_contributions_sek: inputs.cumulative_contributions_sek,
    official: {
      snapshot_date: inputs.snapshot_date,
      nav_sek: inputs.official_nav_sek,
      portfolio_twr_pct: inputs.official_portfolio_twr_pct,
      benchmark_twr_pct: inputs.official_benchmark_twr_pct,
      excess_return_pp: inputs.official_excess_return_pp,
    },
    vix_note: inputs.vix_note,
  };
}

function unavailablePayload(fetchedAt, reason) {
  return {
    status: "unavailable",
    fetched_at: fetchedAt,
    reason,
    label: "Live prices unavailable",
    no_redistribution_notice: NO_REDISTRIBUTION_NOTICE,
  };
}