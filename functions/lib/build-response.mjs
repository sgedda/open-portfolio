import {
  ATTRIBUTION,
  DELAY_MINUTES,
  NO_REDISTRIBUTION_NOTICE,
} from "./constants.mjs";
import { fetchEcbFx } from "./fetch-ecb-fx.mjs";
import { fetchXetraLastPrices } from "./fetch-xetra-delayed.mjs";
import { buildLiveEstimate } from "./live-estimate.mjs";

/**
 * @param {object} inputs
 * @param {typeof fetch} fetchImpl
 */
export async function buildLiveQuotesPayload(inputs, fetchImpl = fetch, meta = {}) {
  const fetchedAt = new Date().toISOString();

  const fx = await fetchEcbFx(fetchImpl);
  if (!fx) {
    return unavailablePayload(fetchedAt, "FX rates unavailable (ECB feed failed).");
  }

  const xetraIsins = [];
  for (const p of inputs.positions || []) {
    if (p.permitted_live_delayed !== false) xetraIsins.push(p.isin);
  }
  if (inputs.benchmark?.isin) xetraIsins.push(inputs.benchmark.isin);

  const xetra = await fetchXetraLastPrices(xetraIsins, fetchImpl, meta.counter);

  /** @type {Map<string, any>} */
  const liveByIsin = new Map();
  for (const [isin, q] of xetra) liveByIsin.set(isin, { ...q, source: "db_xetra" });

  const estimate = buildLiveEstimate(inputs, liveByIsin, fx);
  if (estimate.included_count === 0) {
    return unavailablePayload(
      fetchedAt,
      "No qualifying Xetra delayed trades in the latest files.",
    );
  }

  const subrequest_count =
    meta.counter?.getCount?.() != null ? meta.counter.getCount() : undefined;

  return {
    status: estimate.partial_coverage ? "partial" : "ok",
    fetched_at: fetchedAt,
    ...(subrequest_count != null ? { subrequest_count } : {}),
    delay_minutes: DELAY_MINUTES,
    label:
      "Live estimate (delayed prices, not the official ledger). For learning only — not investment advice.",
    sources: [
      {
        id: "ecb_fx",
        name: ATTRIBUTION.ecb,
        url: "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml",
      },
      {
        id: "db_xetra",
        name: ATTRIBUTION.db,
        url: "https://www.mds.deutsche-boerse.com/mds-en/real-time-data/Delayed-data",
      },
    ],
    attribution_text: `${ATTRIBUTION.ecb}; ${ATTRIBUTION.db}.`,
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
    excluded_live_sources_note: inputs.excluded_live_sources_note,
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