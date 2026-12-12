/** Deterministic plain-language strings for crash lab — numbers only from metrics objects. */

export function fmtPct(x: number): string {
  return (x * 100).toFixed(2) + "%";
}
export function fmtPct1(x: number): string {
  return (x * 100).toFixed(1) + "%";
}

export function formatRecoveryHuman(days: number | string): { main: string; detail?: string } {
  if (typeof days !== "number" || !Number.isFinite(days)) {
    return { main: String(days) };
  }
  const months = Math.floor(days / 30.44);
  const years = Math.floor(months / 12);
  const remM = months % 12;
  let main = "";
  if (years > 0) main += `${years} yr${years > 1 ? "s" : ""}`;
  if (remM > 0) main += (main ? " " : "") + `${remM} mo`;
  if (!main) main = `${days} days`;
  else main += ` (${days} calendar days)`;
  return { main, detail: `${days} calendar days` };
}

/** One-line takeaway above results table — template-filled from precomputed metrics only. */
export function crashTakeawayOneLine(title: string, m: {
  total_return: number;
  bh_total_return: number;
  static_8020_total_return: number;
  max_drawdown: number;
  bh_max_drawdown: number;
  static_8020_max_drawdown: number;
}): string {
  const rr = m.total_return;
  const br = m.bh_total_return;
  const sr = m.static_8020_total_return;
  const vsBh =
    rr > br + 0.002 ? "slightly ahead of" : rr < br - 0.002 ? "behind" : "about even with";
  const vsSt =
    rr > sr + 0.002 ? "ahead of" : rr < sr - 0.002 ? "behind" : "about even with";
  /** Values are negative fractions; more negative = deeper fall. */
  const tol = 0.005;
  const fallCmp =
    m.max_drawdown >= m.bh_max_drawdown - tol && m.max_drawdown <= m.bh_max_drawdown + tol
      ? "about as far as"
      : m.max_drawdown < m.bh_max_drawdown - tol
        ? "farther than"
        : "less far than";
  return (
    `In ${title}, our rules ended ${vsBh} staying fully invested (${fmtPct(rr)} vs ${fmtPct(br)}) ` +
    `but ${vsSt} the fixed 80/20 mix (${fmtPct(sr)}), and fell ${fallCmp} buy-and-hold on portfolio value ` +
    `(max fall ${fmtPct1(m.max_drawdown)} vs ${fmtPct1(m.bh_max_drawdown)}; static 80/20 ${fmtPct1(m.static_8020_max_drawdown)}).`
  );
}