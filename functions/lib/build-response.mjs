import {
  ATTRIBUTION,
  DELAY_MINUTES,
  NO_REDISTRIBUTION_NOTICE,
} from "./constants.mjs";
import { fetchEcbFx } from "./fetch-ecb-fx.mjs";
import { fetchXetraLastPrices } from "./fetch-xetra-delayed.mjs";
import { buildLiveEstimate } from "./live-estimate.mjs";

function summarizeXetraUpstream(diagnostics) {
  if (!diagnostics) return "unknown upstream error";
  const parts = [];
  if (diagnostics.file_list_error) {
    parts.push(`file list ${diagnostics.file_list_error}`);
  } else if (diagnostics.file_list_status != null) {
    parts.push(`file list HTTP ${diagnostics.file_list_status}`);
  }
  const failed = (diagnostics.downloads || []).filter((d) => !d.ok);
  if (failed.length) {
    const codes = [
      ...new Set(
        failed.flatMap((d) => (d.hops || []).map((h) => h.status).filter(Boolean)),
      ),
    ];
    const storageErrs = [
      ...new Set(
        failed.flatMap((d) =>
          (d.hops || [])
            .map((h) => h.storage_error_code)
            .filter(Boolean),
        ),
      ),
    ];
    let failLine = `${failed.length} gzip download(s) failed (HTTP ${codes.join(", ") || "—"})`;
    if (storageErrs.length) failLine += `; GCS ${storageErrs.join(", ")}`;
    parts.push(failLine);
  }
  if (diagnostics.daily_skipped_reason) {
    parts.push(diagnostics.daily_skipped_reason);
  }
  return parts.length ? parts.join("; ") : "deutsche-boerse upstream error";
}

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

  const xetraResult = await fetchXetraLastPrices(xetraIsins, fetchImpl, meta.counter);
  const xetra = xetraResult.prices;
  const xetraDiagnostics = xetraResult.diagnostics;

  /** @type {Map<string, any>} */
  const liveByIsin = new Map();
  for (const [isin, q] of xetra) liveByIsin.set(isin, { ...q, source: "db_xetra" });

  const estimate = buildLiveEstimate(inputs, liveByIsin, fx);
  const subrequest_count =
    meta.counter?.getCount?.() != null ? meta.counter.getCount() : undefined;

  const missingDelayed = (estimate.excluded || []).filter(
    (e) => e.reason !== "no_permitted_delayed_source",
  );
  if (missingDelayed.length > 0) {
    const ids = missingDelayed.map((e) => e.instrument_id).join(", ");
    const upstreamSummary = summarizeXetraUpstream(xetraDiagnostics);
    return unavailablePayload(
      fetchedAt,
      `Deutsche Börse delayed feed incomplete (${ids} missing; ${upstreamSummary}).`,
      { subrequest_count, xetra_diagnostics: xetraDiagnostics },
    );
  }

  if (estimate.included_count === 0) {
    const upstreamSummary = summarizeXetraUpstream(xetraDiagnostics);
    const sourceFailed =
      xetraResult.upstreamFailed ||
      (xetraDiagnostics?.gzip_downloads > 0 && xetraDiagnostics?.successful_decompresses === 0);
    const reason = sourceFailed
      ? `Deutsche Börse delayed feed failed (${upstreamSummary}).`
      : "No qualifying Xetra delayed trades in the latest files.";
    return unavailablePayload(fetchedAt, reason, {
      subrequest_count,
      xetra_diagnostics: xetraDiagnostics,
    });
  }

  const onlyBtcwExcluded =
    !estimate.excluded?.length ||
    estimate.excluded.every((e) => e.reason === "no_permitted_delayed_source");

  return {
    status: onlyBtcwExcluded && estimate.partial_coverage ? "partial" : "ok",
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

function unavailablePayload(fetchedAt, reason, extra = {}) {
  return {
    status: "unavailable",
    fetched_at: fetchedAt,
    reason,
    label: "Live prices unavailable",
    no_redistribution_notice: NO_REDISTRIBUTION_NOTICE,
    ...extra,
  };
}