import { DB_XETRA_API, DB_DOWNLOAD } from "./constants.mjs";
import { decompressGzipBuffer } from "./gzip-multimember.mjs";

/** Xetra cash session (UTC, winter approximation used for minute filenames). */
const SESSION_OPEN_UTC_MIN = 7 * 60;
const SESSION_CLOSE_UTC_MIN = 16 * 60 + 35;
const MAX_MINUTE_FILES = 120;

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
 * Latest trade price per ISIN from Xetra delayed post-trade minute files (session close → open).
 * Daily concatenated gzip is only used as a fallback for still-missing ISINs.
 * @param {string[]} isins
 */
export async function fetchXetraLastPrices(isins, fetchImpl = fetch) {
  const want = new Set(isins.filter(Boolean));
  const out = new Map();
  if (want.size === 0) return out;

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

  const minuteNames = files
    .filter((f) => !f.includes("-daily-"))
    .map((name) => ({ name, meta: parseMinuteFileMeta(name) }))
    .filter((x) => x.meta && x.meta.sessionDate === sessionDate && isXetraTradingMinute(x.meta))
    .sort((a, b) => b.meta.minuteOfDayUtc - a.meta.minuteOfDayUtc)
    .map((x) => x.name);

  let loaded = 0;
  for (const name of minuteNames) {
    if (loaded >= MAX_MINUTE_FILES) break;
    if (missingIsins(want, out, sessionDate).length === 0) break;
    await loadGzipFile(name, want, out, fetchImpl);
    loaded += 1;
  }

  if (missingIsins(want, out, sessionDate).length > 0 && daily[0]) {
    await loadGzipFile(daily[0], want, out, fetchImpl);
  }

  return out;
}

async function loadGzipFile(name, want, out, fetchImpl) {
  const dl = await fetchImpl(`${DB_DOWNLOAD}${encodeURIComponent(name)}`);
  if (!dl.ok) return;
  const buf = await dl.arrayBuffer();
  const text = await decompressGzipBuffer(buf);
  if (text) ingestXetraNdjson(text, want, out);
}