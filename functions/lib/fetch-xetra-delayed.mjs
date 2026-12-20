import {
  DB_XETRA_API,
  DB_DOWNLOAD,
  WORKER_SUBREQUEST_LIMIT,
} from "./constants.mjs";
import { decompressGzipBuffer } from "./gzip-multimember.mjs";

/** Each gzip minute download is API 301 + signed storage URL (two Worker subrequests). */
const SUBREQUESTS_PER_GZIP_FILE = 2;
/** Hard cap so a bad minute file cannot scan the whole late session past Worker limits. */
const MAX_GZIP_DOWNLOADS = 20;

/** Xetra cash session (UTC, winter approximation used for minute filenames). */
const SESSION_OPEN_UTC_MIN = 7 * 60;
const SESSION_CLOSE_UTC_MIN = 16 * 60 + 35;
/** Prefer the last hour of the session — closing prints cluster here (~16:19–16:36). */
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

/**
 * @param {typeof fetch} fetchImpl
 * @param {() => number} subrequestsUsed
 */
function remainingBudget(subrequestsUsed) {
  return Math.max(0, WORKER_SUBREQUEST_LIMIT - subrequestsUsed());
}

/**
 * Latest trade price per ISIN from Xetra delayed post-trade minute files (session close → open).
 * Avoids the large multi-member daily file unless minute coverage is insufficient.
 * @param {string[]} isins
 * @param {typeof fetch} fetchImpl
 * @param {{ getCount?: () => number }} [counter]
 */
export async function fetchXetraLastPrices(isins, fetchImpl = fetch, counter = null) {
  const want = new Set(isins.filter(Boolean));
  const out = new Map();
  if (want.size === 0) return out;

  const used = () => counter?.getCount?.() ?? 0;

  if (remainingBudget(used) < 2) return out;

  const listRes = await fetchImpl(DB_XETRA_API);
  if (!listRes.ok) return out;
  const list = await listRes.json();
  const files = list.CurrentFiles || list.currentFiles || [];
  if (!files.length) return out;

  const daily = files.filter((f) => f.includes("-daily-"));
  const sessionDate =
    (daily[0] && parseDailySessionDate(daily[0])) ||
    parseMinuteFileMeta(files.find((f) => !f.includes("-daily-")) || "")?.sessionDate ||
    null;

  if (!sessionDate) return out;

  let minuteNames = files
    .filter((f) => !f.includes("-daily-"))
    .map((name) => ({ name, meta: parseMinuteFileMeta(name) }))
    .filter((x) => x.meta && x.meta.sessionDate === sessionDate && isXetraTradingMinute(x.meta))
    .sort((a, b) => b.meta.minuteOfDayUtc - a.meta.minuteOfDayUtc);

  let gzipDownloads = 0;

  async function scanMinuteWindow(scanFromUtcMin) {
    const names = minuteNames
      .filter((x) => x.meta.minuteOfDayUtc >= scanFromUtcMin)
      .map((x) => x.name);
    for (const name of names) {
      if (missingIsins(want, out, sessionDate).length === 0) break;
      if (gzipDownloads >= MAX_GZIP_DOWNLOADS) break;
      if (remainingBudget(used) < SUBREQUESTS_PER_GZIP_FILE) break;
      await loadGzipFile(name, want, out, fetchImpl, counter);
      gzipDownloads += 1;
    }
  }

  await scanMinuteWindow(SESSION_SCAN_FROM_UTC_MIN);

  return out;
}

async function loadGzipFile(name, want, out, fetchImpl, counter) {
  const dl = await fetchImpl(`${DB_DOWNLOAD}${encodeURIComponent(name)}`);
  counter?.noteSubrequest?.();
  if (!dl.ok) return;
  const buf = await dl.arrayBuffer();
  const text = await decompressGzipBuffer(buf);
  if (text) ingestXetraNdjson(text, want, out);
}

/** @returns {number} upper bound of fetch calls for a full close-to-open minute scan at budget */
export function xetraMinuteScanUpperBound(minuteFileCount, scanFromUtcMin = SESSION_SCAN_FROM_UTC_MIN) {
  const from = scanFromUtcMin;
  const to = SESSION_CLOSE_UTC_MIN;
  const minutesSpan = Math.max(0, to - from + 1);
  return Math.min(minuteFileCount, minutesSpan, WORKER_SUBREQUEST_LIMIT);
}