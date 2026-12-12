export type ValueContextBullet = {
  text: string;
  sources: { title: string; url: string }[];
};

export type ValueContext = {
  last_reviewed?: string;
  structural_bullets?: ValueContextBullet[];
  what_would_change?: string;
  not_a_trap_signals?: ValueContextBullet[];
  opinions?: string[];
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
    note?: string;
  };
  context?: ValueContext | null;
  note?: string;
};

export type CheapVsHistoryPayload = {
  disclaimer: string;
  generated_at?: string;
  regional_source_as_of?: string;
  method_note?: string;
  items: CheapVsHistoryItem[];
  not_covered: { name: string; reason: string }[];
};