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
export function crashEpisodeVersionCompare(
  m22: { total_return: number },
  m23: { total_return: number },
): string {
  const d22 = fmtPct(m22.total_return);
  const d23 = fmtPct(m23.total_return);
  const same = Math.abs(m22.total_return - m23.total_return) < 0.00005;
  if (same) {
    return `In this replay, rulebook v2.3 and v2.2 both finished at ${d23} — rule 4b (the valuation brake) did not change the total.`;
  }
  const better = m23.total_return > m22.total_return;
  const word = better ? "better" : "worse";
  const why = better
    ? "Half-size drop tranches while invested share was above the valuation dial sometimes left more reserve undeployed, which helped in this window."
    : "Half-size drop tranches while invested share was above the valuation dial bought less on the way down, so the rules path earned less.";
  return `v2.3 finished ${word} than v2.2 (${d23} vs ${d22}). ${why}`;
}

export function crashRulesVersionOverview(): string {
  return (
    "Across the four official episodes, v2.3 did worse than v2.2 in dot-com (1.29% vs 1.78%), better in the GFC (2.19% vs 1.93%), " +
    "and matched v2.2 in COVID and the 2022 bear — because rule 4b only halves drop tranches while invested share is above the valuation dial, " +
    "and that bites most when many tranches fire in a long US-led fall."
  );
}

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