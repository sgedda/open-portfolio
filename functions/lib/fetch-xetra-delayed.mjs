import { DB_XETRA_API, DB_DOWNLOAD } from "./constants.mjs";

/**
 * Latest trade price per ISIN from the newest Xetra delayed post-trade minute file.
 * @param {string[]} isins
 * @returns {Promise<Map<string, { price: number, currency: string, trade_time: string }>>}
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

  const maxFiles = Math.min(5, files.length);
  for (let fi = 0; fi < maxFiles && out.size < want.size; fi++) {
    const name = files[fi];
    const dl = await fetchImpl(`${DB_DOWNLOAD}${encodeURIComponent(name)}`);
    if (!dl.ok) continue;
    const buf = await dl.arrayBuffer();
    const text = await decompressGzip(buf);
    if (!text) continue;
    for (const line of text.split("\n")) {
      if (!line.trim()) continue;
      let row;
      try {
        row = JSON.parse(line);
      } catch {
        continue;
      }
      const isin = row.instrumentIdentificationCode;
      if (!want.has(isin) || out.has(isin)) continue;
      const price = Number(row.price);
      if (!Number.isFinite(price)) continue;
      out.set(isin, {
        price,
        currency: row.priceCurrency || "EUR",
        trade_time: row.tradingDateAndTime || row.publicationDateAndTime || "",
      });
    }
  }
  return out;
}

async function decompressGzip(buf) {
  try {
    if (typeof DecompressionStream !== "undefined") {
      const ds = new DecompressionStream("gzip");
      const stream = new Blob([buf]).stream().pipeThrough(ds);
      return await new Response(stream).text();
    }
  } catch {
    /* fallback below */
  }
  try {
    const { gunzipSync } = await import("node:zlib");
    return gunzipSync(Buffer.from(buf)).toString("utf8");
  } catch {
    return null;
  }
}