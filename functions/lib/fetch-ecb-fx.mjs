import { ECB_DAILY_XML } from "./constants.mjs";

/** @returns {{ EUR_USD: number, EUR_SEK: number, as_of: string } | null} */
export async function fetchEcbFx(fetchImpl = fetch) {
  const res = await fetchImpl(ECB_DAILY_XML, {
    headers: { Accept: "application/xml" },
  });
  if (!res.ok) return null;
  const xml = await res.text();
  const timeMatch = xml.match(/<Cube\s+time=['"]([^'"]+)['"]/);
  const as_of = timeMatch ? timeMatch[1] : "";
  const rates = {};
  for (const m of xml.matchAll(/<Cube\s+currency=['"]([^'"]+)['"]\s+rate=['"]([^'"]+)['"]/g)) {
    rates[m[1]] = parseFloat(m[2]);
  }
  if (!rates.USD || !rates.SEK) return null;
  return { EUR_USD: rates.USD, EUR_SEK: rates.SEK, as_of };
}

/** @param {{ EUR_USD: number, EUR_SEK: number }} fx */
export function priceToSek(price, currency, fx) {
  const c = (currency || "EUR").toUpperCase();
  if (c === "SEK") return price;
  if (c === "EUR") return price * fx.EUR_SEK;
  if (c === "USD") return (price / fx.EUR_USD) * fx.EUR_SEK;
  return null;
}