const RETRYABLE = new Set([429, 502, 503, 504]);
const MAX_ATTEMPTS = 3;
const RETRY_DELAY_MS = 1100;

/** @typedef {{ hop: string, status: number, redirect_followed?: boolean }} HopStatus */

/**
 * @param {number} ms
 */
export function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Download one Deutsche Börse gzip via download API (301 + short-lived signed storage URL).
 * Follows redirect immediately; retries on 429/503. Never logs signed URLs.
 * @param {string} fileName e.g. DETR-posttrade-daily-2026-12-18.json.gz
 * @param {string} downloadBase
 * @param {typeof fetch} fetchImpl
 * @param {{ getCount?: () => number, noteSubrequest?: () => void }} [counter]
 * @returns {Promise<{ ok: boolean, buffer?: ArrayBuffer, hops: HopStatus[], error?: string }>}
 */
export async function fetchDbGzipFile(fileName, downloadBase, fetchImpl, counter) {
  const apiUrl = `${downloadBase}${encodeURIComponent(fileName)}`;
  /** @type {HopStatus[]} */
  const hops = [];

  for (let attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
    if (attempt > 0) await sleep(RETRY_DELAY_MS);

    const hop1 = await fetchImpl(apiUrl, { redirect: "manual" });
    hops.push({ hop: "download_api", status: hop1.status });

    if (RETRYABLE.has(hop1.status)) continue;

    if (hop1.status >= 300 && hop1.status < 400) {
      const loc = hop1.headers.get("Location");
      if (!loc) {
        return { ok: false, hops, error: "download_redirect_missing_location" };
      }
      const hop2 = await fetchImpl(loc, { redirect: "follow" });
      hops.push({ hop: "storage", status: hop2.status, redirect_followed: true });
      if (RETRYABLE.has(hop2.status)) continue;
      if (!hop2.ok) {
        return { ok: false, hops, error: `storage_http_${hop2.status}` };
      }
      const buffer = await hop2.arrayBuffer();
      return { ok: true, buffer, hops };
    }

    if (!hop1.ok) {
      return { ok: false, hops, error: `download_api_http_${hop1.status}` };
    }
    const buffer = await hop1.arrayBuffer();
    return { ok: true, buffer, hops };
  }

  return { ok: false, hops, error: "download_retries_exhausted" };
}

/**
 * @param {HopStatus[]} hops
 */
export function hopsHadRetryableFailure(hops) {
  return hops.some((h) => RETRYABLE.has(h.status));
}