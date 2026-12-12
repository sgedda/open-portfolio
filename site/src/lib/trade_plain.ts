/** Plain one-line trade explanations (numbers and rule ids preserved in details). */

const RULE_LEAD: Record<string, string> = {
  "§4": "Buy step after a large enough drop from the recent high.",
  "§4a": "Extra buy when the fear index (VIX) closed at a high panic level.",
  "§5": "Deploy cash because the valuation dial moved toward more invested.",
  "§7": "Quarterly rebalance — trim a winner to buy a laggard in the basket.",
  "§8": "Take partial profits after a large gain in a theme.",
  "§8b": "Sell back part of an earlier dip-buy when conditions unwind.",
  launch: "Opening trades on launch day using the published rulebook.",
};

export function tradePlainLead(ruleId: string): string {
  if (!ruleId) return "Trade recorded in the public ledger.";
  for (const [key, text] of Object.entries(RULE_LEAD)) {
    if (ruleId.includes(key)) return text;
  }
  return "Trade that follows a published rule in the rulebook.";
}

export function tradePlainSentence(t: { note?: string; rule_id?: string }): string {
  const lead = tradePlainLead(t.rule_id || "");
  const note = (t.note || "").trim();
  if (!note) return lead;
  const first = note.split(/(?<=[.!?])\s+/)[0];
  if (first.length < 120) return `${lead} ${first}`;
  return `${lead} ${note.slice(0, 140)}…`;
}