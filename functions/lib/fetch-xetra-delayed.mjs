import {
  DB_XETRA_API,
  DB_DOWNLOAD,
  WORKER_SUBREQUEST_LIMIT,
} from "./constants.mjs";
import { decompressGzipBuffer } from "./gzip-multimember.mjs";
import { fetchDbGzipFile, sleep } from "./fetch-db-gzip.mjs";

/** Cloudflare follows redirects; budget two subrequests per gzip file when applicable. */
const SUBREQUESTS_PER_GZIP_FILE = 2;
const MAX_GZIP_DOWNLOADS = 18;
/** Daily gz is ~17MB — only attempt when minutes failed and buffer size is acceptable. */
const MAX_DAILY_BYTES = 12 * 1024 * 1024;
/** Pause between minute downloads on Workers to reduce upstream 429 rate limits. */
async function interFileDelay() {
  if (typeof caches === "undefined") return;
  await sleep(200);
}

/** Xetra cash session (UTC, winter approximation used for minute filenames). */
const SESSION_OPEN_UTC_MIN = 7 * 60;
const SESSION_CLOSE_UTC_MIN = 16 * 60 + 35;
const SESSION_SCAN_FROM_UTC_MIN = 16 * 60;

/**
 * @param {Map<string, object>} out
 * @param {Set<string>} want
 * @param {object} row
 */
export function upsertXetraTrade(out, want, row) {
  const isin = row.instrumentIdentificationCode;
  if (!isin || !want.has(isin)) return;
  const price = Number(row.price);
  if (!Number.isFinite(price)) return;
  const trade_time = row.tradingDateAndTime || row.publicationDateAndTime || "";
  const prev = out.get(isin);
  if (!prev || trade_time > prev.trade_time) {
    out.set(isin, {
      price,
      currency: row.priceCurrency || "EUR",
      trade_time,
    });
  }
}

/** @param {string} text @param {Set<string>} want */
export function ingestXetraNdjson(text, want, out) {
  for (const line of text.split("\n")) {
    if (!line.trim()) continue;
    try {
      upsertXetraTrade(out, want, JSON.parse(line));
    } catch {
      /* skip bad line */
    }
  }
}

/** @param {string} name e.g. DETR-posttrade-2026-12-18T16_30.json.gz */
export function parseMinuteFileMeta(name) {
  const m = name.match(/(\d{4}-\d{2}-\d{2})T(\d{2})_(\d{2})\.json\.gz$/);
  if (!m) return null;
  const mins = Number(m[2]) * 60 + Number(m[3]);
  return { sessionDate: m[1], minuteOfDayUtc: mins };
}

export function isXetraTradingMinute(meta) {
  if (!meta) return false;
  return (
    meta.minuteOfDayUtc >= SESSION_OPEN_UTC_MIN &&
    meta.minuteOfDayUtc <= SESSION_CLOSE_UTC_MIN
  );
}

function parseDailySessionDate(name) {
  const m = name.match(/-daily-(\d{4}-\d{2}-\d{2})\.json\.gz$/);
  return m ? m[1] : null;
}

function missingIsins(want, out, sessionDate) {
  const miss = [];
  for (const isin of want) {
    const q = out.get(isin);
    if (!q?.trade_time?.startsWith(sessionDate)) miss.push(isin);
  }
  return miss;
}

function remainingBudget(subrequestsUsed) {
  return Math.max(0, WORKER_SUBREQUEST_LIMIT - subrequestsUsed());
}

/**
 * @typedef {{ file: string, hops: import('./fetch-db-gzip.mjs').HopStatus[], ok: boolean, bytes?: number, decompress_ok?: boolean, trades_matched?: number, error?: string }} DownloadDiag
 */

/**
 * @param {string} name
 * @param {Set<string>} want
 * @param {Map<string, object>} out
 * @param {string} sessionDate
 * @param {typeof fetch} fetchImpl
 * @param {object} counter
 * @param {DownloadDiag[]} downloadLog
 * @returns {Promise<boolean>} true if decompression yielded any new trades for session
 */
async function ingestGzipFile(name, want, out, sessionDate, fetchImpl, counter, downloadLog) {
  const before = missingIsins(want, out, sessionDate).length;
  const dl = await fetchDbGzipFile(name, DB_DOWNLOAD, fetchImpl, counter);
  /** @type {DownloadDiag} */
  const entry = {
    file: name,
    hops: dl.hops,
    ok: dl.ok,
    error: dl.error,
  };
  downloadLog.push(entry);

  if (!dl.ok || !dl.buffer) return false;

  entry.bytes = dl.buffer.byteLength;
  const text = await decompressGzipBuffer(dl.buffer);
  entry.decompress_ok = Boolean(text);
  if (!text) return false;

  const sizeBefore = out.size;
  ingestXetraNdjson(text, want, out);
  entry.trades_matched = out.size - sizeBefore;
  const after = missingIsins(want, out, sessionDate).length;
  return after < before || entry.trades_matched > 0;
}

/**
 * @param {string[]} isins
 * @param {typeof fetch} fetchImpl
 * @param {{ getCount?: () => number, noteSubrequest?: () => void }} [counter]
 * @returns {Promise<{ prices: Map<string, object>, diagnostics: object, upstreamFailed: boolean }>}
 */
export async function fetchXetraLastPrices(isins, fetchImpl = fetch, counter = null) {
  const want = new Set(isins.filter(Boolean));
  /** @type {Map<string, object>} */
  const out = new Map();
  /** @type {DownloadDiag[]} */
  const downloads = [];

  const used = () => counter?.getCount?.() ?? 0;

  const diagnostics = {
    file_list_status: null,
    file_list_error: null,
    session_date: null,
    downloads,
    gzip_downloads: 0,
    successful_decompresses: 0,
    daily_attempted: false,
    daily_skipped_reason: null,
  };

  if (want.size === 0) {
    return { prices: out, diagnostics, upstreamFailed: false };
  }

  if (remainingBudget(used) < 2) {
    diagnostics.file_list_error = "subrequest_budget_exhausted_before_list";
    return { prices: out, diagnostics, upstreamFailed: true };
  }

  let listRes;
  for (let attempt = 0; attempt < 3; attempt++) {
    if (attempt > 0) await sleep(RETRY_DELAY_MS);
    listRes = await fetchImpl(DB_XETRA_API);
    diagnostics.file_list_status = listRes.status;
    if (listRes.ok) break;
    if (![429, 502, 503, 504].includes(listRes.status)) break;
  }

  if (!listRes?.ok) {
    diagnostics.file_list_error = `file_list_http_${listRes?.status ?? "unknown"}`;
    return { prices: out, diagnostics, upstreamFailed: true };
  }

  const list = await listRes.json();
  const files = list.CurrentFiles || list.currentFiles || [];
  if (!files.length) {
    diagnostics.file_list_error = "file_list_empty";
    return { prices: out, diagnostics, upstreamFailed: true };
  }

  const daily = files.filter((f) => f.includes("-daily-"));
  const sessionDate =
    (daily[0] && parseDailySessionDate(daily[0])) ||
    parseMinuteFileMeta(files.find((f) => !f.includes("-daily-")) || "")?.sessionDate ||
    null;

  diagnostics.session_date = sessionDate;
  if (!sessionDate) {
    diagnostics.file_list_error = "session_date_unknown";
    return { prices: out, diagnostics, upstreamFailed: true };
  }

  const minuteNames = files
    .filter((f) => !f.includes("-daily-"))
    .map((name) => ({ name, meta: parseMinuteFileMeta(name) }))
    .filter((x) => x.meta && x.meta.sessionDate === sessionDate && isXetraTradingMinute(x.meta))
    .sort((a, b) => b.meta.minuteOfDayUtc - a.meta.minuteOfDayUtc)
    .map((x) => x.name);

  let gzipDownloads = 0;

  async function scanMinutes(scanFromUtcMin) {
    const names = minuteNames.filter((name) => {
      const meta = parseMinuteFileMeta(name);
      return meta && meta.minuteOfDayUtc >= scanFromUtcMin;
    });
    for (const name of names) {
      if (missingIsins(want, out, sessionDate).length === 0) break;
      if (gzipDownloads >= MAX_GZIP_DOWNLOADS) break;
      if (remainingBudget(used) < SUBREQUESTS_PER_GZIP_FILE) break;
      const ok = await ingestGzipFile(name, want, out, sessionDate, fetchImpl, counter, downloads);
      gzipDownloads += 1;
      diagnostics.gzip_downloads = gzipDownloads;
      if (ok) diagnostics.successful_decompresses += 1;
      await interFileDelay();
    }
  }

  await scanMinutes(SESSION_SCAN_FROM_UTC_MIN);

  const stillMissing = missingIsins(want, out, sessionDate).length > 0;
  const anyDecompress = diagnostics.successful_decompresses > 0;

  if (
    stillMissing &&
    daily[0] &&
    !anyDecompress &&
    remainingBudget(used) >= SUBREQUESTS_PER_GZIP_FILE
  ) {
    diagnostics.daily_attempted = true;
    const dl = await fetchDbGzipFile(daily[0], DB_DOWNLOAD, fetchImpl, counter);
    const dailyEntry = {
      file: daily[0],
      hops: dl.hops,
      ok: dl.ok,
      error: dl.error,
    };
    downloads.push(dailyEntry);
    diagnostics.gzip_downloads += 1;

    if (dl.ok && dl.buffer) {
      dailyEntry.bytes = dl.buffer.byteLength;
      if (dl.buffer.byteLength > MAX_DAILY_BYTES) {
        diagnostics.daily_skipped_reason = "daily_file_too_large_for_worker";
        dailyEntry.error = "daily_too_large";
      } else {
        const text = await decompressGzipBuffer(dl.buffer);
        dailyEntry.decompress_ok = Boolean(text);
        if (text) {
          ingestXetraNdjson(text, want, out);
          diagnostics.successful_decompresses += 1;
        }
      }
    }
  }

  const upstreamFailed =
    diagnostics.file_list_error != null ||
    (out.size === 0 && downloads.length > 0 && downloads.every((d) => !d.ok));

  return {
    prices: out,
    diagnostics,
    upstreamFailed,
  };
}

/** Backwards-compat helper for tests expecting a Map only. */
export async function fetchXetraLastPricesMap(isins, fetchImpl, counter) {
  const { prices } = await fetchXetraLastPrices(isins, fetchImpl, counter);
  return prices;
}

/** @returns {number} upper bound of fetch calls for a full close-to-open minute scan at budget */
export function xetraMinuteScanUpperBound(minuteFileCount, scanFromUtcMin = SESSION_SCAN_FROM_UTC_MIN) {
  const from = scanFromUtcMin;
  const to = SESSION_CLOSE_UTC_MIN;
  const minutesSpan = Math.max(0, to - from + 1);
  return Math.min(minuteFileCount, minutesSpan, WORKER_SUBREQUEST_LIMIT);
}