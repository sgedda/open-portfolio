/** @returns {boolean} true when response may be cached (full Xetra set; at most BTCW excluded). */
export function liveQuotesPayloadIsComplete(payload) {
  if (!payload || payload.status === "unavailable") return false;
  const est = payload.estimate;
  if (!est || !(est.included_count > 0)) return false;
  const excluded = est.excluded || [];
  return excluded.every((e) => e.reason === "no_permitted_delayed_source");
}