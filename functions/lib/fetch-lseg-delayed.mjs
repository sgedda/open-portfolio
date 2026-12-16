import { LSEG_FILES_API, LSEG_DOWNLOAD_API } from "./constants.mjs";

/**
 * @param {string[]} isins
 * @returns {Promise<Map<string, { price: number, currency: string, trade_time: string }>>}
 */
export async function fetchLsegXlonLastPrices(isins, fetchImpl = fetch) {
  const want = new Set(isins.filter(Boolean));
  const out = new Map();
  if (want.size === 0) return out;

  const filesRes = await fetchImpl(LSEG_FILES_API);
  if (!filesRes.ok) return out;
  const filesJson = await filesRes.json();
  const details =
    filesJson?.result?.initialPayloadResponse?.fileDetails ||
    filesJson?.fileDetails ||
    {};
  const postKey =
    Object.keys(details).find((k) => k.toLowerCase().includes("lse post-trade")) ||
    "LSE Post-Trade Documents";
  const entries = details[postKey] || [];
  if (!entries.length) return out;

  const sorted = [...entries].sort((a, b) => (a.fileName < b.fileName ? 1 : -1));
  const maxTry = Math.min(5, sorted.length);
  for (let i = 0; i < maxTry && out.size < want.size; i++) {
    const item = sorted[i];
    const key = decodeURIComponent(item.fileKey || item.fileName);
    const signRes = await fetchImpl(`${LSEG_DOWNLOAD_API}?fileName=${encodeURIComponent(key)}`);
    if (!signRes.ok) continue;
    const signJson = await signRes.json();
    const url = signJson?.result?.preSignedUrl || signJson?.preSignedUrl;
    if (!url) continue;
    const csvRes = await fetchImpl(url);
    if (!csvRes.ok) continue;
    const text = await csvRes.text();
    const lines = text.split(/\r?\n/).filter(Boolean);
    if (lines.length < 2) continue;
    const header = lines[0].split(";");
    const isinIdx = header.findIndex((h) => /instrumentIdentificationCode/i.test(h));
    const priceIdx = header.findIndex((h) => /mifidPrice|^price$/i.test(h));
    const ccyIdx = header.findIndex((h) => /priceCurrency/i.test(h));
    const timeIdx = header.findIndex((h) => /tradingDateAndTime/i.test(h));
    if (isinIdx < 0 || priceIdx < 0) continue;
    for (let li = 1; li < lines.length; li++) {
      const cols = lines[li].split(";");
      const isin = cols[isinIdx];
      if (!want.has(isin)) continue;
      const price = parseFloat(cols[priceIdx]);
      if (!Number.isFinite(price)) continue;
      const prev = out.get(isin);
      const trade_time = timeIdx >= 0 ? cols[timeIdx] : "";
      if (!prev || trade_time >= prev.trade_time) {
        out.set(isin, {
          price,
          currency: ccyIdx >= 0 ? cols[ccyIdx] || "GBP" : "GBP",
          trade_time,
        });
      }
    }
  }
  return out;
}