const RETRYABLE = new Set([429, 502, 503, 504]);
const MAX_ATTEMPTS = 3;
const RETRY_DELAY_MS = 1100;

/** @typedef {{ hop: string, status: number, redirect_followed?: boolean, storage_error_code?: string }} HopStatus */

/**
 * @param {number} ms
 */
export function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * GCS error bodies are small XML; never log or return signed URLs.
 * @param {Response} res
 * @returns {Promise<string | null>}
 */
async function readGcsErrorCode(res) {
  if (res.ok) return null;
  try {
    const text = (await res.text()).slice(0, 4096);
    const m = text.match(/<Code>([^<]+)<\/Code>/);
    return m ? m[1] : null;
  } catch {
    return null;
  }
}

/**
 * @param {HopStatus[]} hops
 */
function lastStorageHop(hops) {
  for (let i = hops.length - 1; i >= 0; i--) {
    if (hops[i].hop === "storage") return hops[i];
  }
  return null;
}

/**
 * Download one Deutsche Börse gzip via download API (301 → signed storage URL).
 * Signed storage links expire in ~2s (X-Goog-Expires=2); use manual redirect and
 * start the storage fetch immediately. Retries without delay on ExpiredToken.
 * @param {string} fileName e.g. DETR-posttrade-daily-2026-12-18.json.gz
 * @param {string} downloadBase
 * @param {typeof fetch} fetchImpl
 * @returns {Promise<{ ok: boolean, buffer?: ArrayBuffer, hops: HopStatus[], error?: string }>}
 */
export async function fetchDbGzipFile(fileName, downloadBase, fetchImpl, _counter) {
  const apiUrl = `${downloadBase}${encodeURIComponent(fileName)}`;
  /** @type {HopStatus[]} */
  const hops = [];

  for (let attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
    if (attempt > 0) {
      const expired = lastStorageHop(hops)?.storage_error_code === "ExpiredToken";
      if (!expired) await sleep(RETRY_DELAY_MS);
    }

    const hop1 = await fetchImpl(apiUrl, { redirect: "manual" });
    hops.push({ hop: "download_api", status: hop1.status });

    if (RETRYABLE.has(hop1.status)) continue;

    if (hop1.status >= 300 && hop1.status < 400) {
      const locRaw = hop1.headers.get("Location");
      if (!locRaw?.trim()) {
        return { ok: false, hops, error: "download_redirect_missing_location" };
      }
      const storageUrl = locRaw.trim();
      const drain301 = hop1.arrayBuffer().catch(() => new ArrayBuffer(0));

      const hop2 = await fetchImpl(storageUrl, { redirect: "manual" });
      await drain301;

      /** @type {HopStatus} */
      const storageHop = { hop: "storage", status: hop2.status, redirect_followed: true };
      if (!hop2.ok) {
        storageHop.storage_error_code = (await readGcsErrorCode(hop2)) ?? undefined;
      }
      hops.push(storageHop);

      if (RETRYABLE.has(hop2.status)) continue;

      if (
        hop2.status === 400 &&
        storageHop.storage_error_code === "ExpiredToken" &&
        attempt < MAX_ATTEMPTS - 1
      ) {
        continue;
      }
      if (hop2.status === 400 && attempt < MAX_ATTEMPTS - 1) continue;

      if (!hop2.ok) {
        const code = storageHop.storage_error_code ? `_${storageHop.storage_error_code}` : "";
        return { ok: false, hops, error: `storage_http_${hop2.status}${code}` };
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