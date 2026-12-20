import { DB_XETRA_API, DB_DOWNLOAD } from "./constants.mjs";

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

/**
 * Latest trade price per ISIN from Xetra delayed post-trade files (daily + recent minutes).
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
  const minute = files.filter((f) => !f.includes("-daily-"));

  async function loadFile(name) {
    const dl = await fetchImpl(`${DB_DOWNLOAD}${encodeURIComponent(name)}`);
    if (!dl.ok) return;
    const buf = await dl.arrayBuffer();
    const text = await decompressGzip(buf);
    if (text) ingestXetraNdjson(text, want, out);
  }

  for (const name of daily.slice(0, 2)) {
    await loadFile(name);
  }
  for (const name of minute.slice(0, 12)) {
    await loadFile(name);
  }

  return out;
}

async function decompressGzip(buf) {
  if (typeof DecompressionStream === "undefined") return null;
  try {
    const ds = new DecompressionStream("gzip");
    const stream = new Blob([buf]).stream().pipeThrough(ds);
    return await new Response(stream).text();
  } catch {
    return null;
  }
}