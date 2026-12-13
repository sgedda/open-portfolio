export type ValueContextBullet = {
  text: string;
  sources: { title: string; url: string }[];
};

export type FederalDebtGdpChart = {
  series_id: string;
  source_url: string;
  download_url?: string;
  fetched_at?: string;
  fetched_at_plain?: string;
  license_note?: string;
  unit: string;
  latest: { date: string; value: number; value_display: string };
  points: { date: string; value: number }[];
  caption: string;
  caveat: string;
  timing_note: string;
};

export type StayExpensiveNote = {
  title: string;
  framing: string;
  for_arguments: ValueContextBullet[];
  against_arguments: ValueContextBullet[];
  debt_gdp_chart?: FederalDebtGdpChart;
  v23_brake_note?: string;
  last_reviewed?: string;
};

export type ValueContext = {
  last_reviewed?: string;
  structural_bullets?: ValueContextBullet[];
  what_would_change?: string;
  not_a_trap_signals?: ValueContextBullet[];
  opinions?: Array<string | { text: string }>;
};

export type CheapVsHistoryItem = {
  id: string;
  name: string;
  kind: string;
  metric: string;
  value: number;
  value_display: string;
  unit: string;
  as_of: string;
  percentile: number | null;
  history_window: string;
  band: string;
  band_label: string;
  source_provider: string;
  source_name: string;
  source_url: string;
  series_id?: string;
  indicator_href?: string;
  indicator_link_label?: string;
  license_note?: string;
  history_chart?: {
    points: { date: string; value: number }[];
    median?: number | null;
    window?: string;
    note?: string;
  };
  hist_median?: number;
  hist_min?: number;
  hist_max?: number;
  portfolio_disclosure?: {
    holdings?: string[];
    thesis?: string | null;
    rulebook_href?: string;
    note?: string;
  };
  context?: ValueContext | null;
  stay_expensive_note?: StayExpensiveNote;
  note?: string;
  cheap_episodes?: CheapEpisodeStats;
  cheap_episodes_compact?: string | null;
};

/** Human-readable percentile (avoid “17.3th”). */
export function formatPercentileLabel(pct: number | null | undefined): string {
  if (pct == null || Number.isNaN(pct)) return "—";
  return `percentile ${pct}`;
}

export function opinionText(o: string | { text: string }): string {
  const raw = typeof o === "string" ? o : o.text;
  return raw.replace(/^\(Our (portfolio|read)\)\s*/i, "").trim();
}

export type CheapEpisodeStats = {
  available: boolean;
  reason?: string;
  cheap_band_max_percentile?: number;
  episode_count?: number;
  longest_duration_months?: number;
  median_duration_months?: number;
  worst_further_change_pct_across_episodes?: number | null;
  note?: string;
  episode_rule?: string;
};

export type CheapVsHistoryPayload = {
  disclaimer: string;
  section_explainer?: {
    title: string;
    body: string;
    quote: string;
    quote_attribution: string;
    rules_wait: string;
  };
  generated_at?: string;
  regional_source_as_of?: string;
  method_note?: string;
  source_terms_note?: string;
  items: CheapVsHistoryItem[];
  not_covered: { name: string; reason: string }[];
};