const RETRYABLE = new Set([429, 502, 503, 504]);
const MAX_ATTEMPTS = 2;
const RETRY_DELAY_MS = 1100;

/** @typedef {{ hop: string, status: number, redirect_followed?: boolean }} HopStatus */

/**
 * @param {number} ms
 */
export function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Download one Deutsche Börse gzip via download API (301 → signed storage URL).
 * Uses automatic redirect follow so the runtime requests the signed URL unchanged.
 * Retries on 429/503 and on HTTP 400 (often expired signed URL). Never logs URLs.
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

    const res = await fetchImpl(apiUrl, { redirect: "follow" });
    const redirectFollowed = Boolean(res.redirected);
    hops.push({ hop: "download", status: res.status, redirect_followed: redirectFollowed });
    if (redirectFollowed) counter?.noteSubrequest?.();

    if (RETRYABLE.has(res.status)) continue;
    if (res.status === 400 && attempt < MAX_ATTEMPTS - 1) continue;

    if (!res.ok) {
      return { ok: false, hops, error: `download_http_${res.status}` };
    }
    const buffer = await res.arrayBuffer();
    return { ok: true, buffer, hops };
  }

  return { ok: false, hops, error: "download_retries_exhausted" };
}