// Mirrors backend/api/schemas.py. Keep in sync (docs/API.md explains the contract workflow).
export type Sentiment = 'Positive' | 'Neutral' | 'Negative';
export type Origin = 'live' | 'cached' | 'synthetic' | 'upload';

export interface AppInfo {
  name: string;
  developer: string;
  store: string;
  app_id: string;
  icon: string;
  rating: number | null;
  store_url: string;
  synthetic: boolean;
}

export interface SearchResponse {
  results: AppInfo[];
  warnings: string[];
}

export interface SourceStatus {
  source: string;
  status: 'ok' | 'empty' | 'failed';
  count: number;
  origin: 'live' | 'cached' | null;
  message: string | null;
}

export interface CollectResponse {
  dataset_id: string | null;
  added: number;
  total: number;
  sources: SourceStatus[];
}

export interface DatasetMeta {
  id: string;
  label: Origin;
  created_at: string;
  updated_at: string;
  review_count: number;
  app: AppInfo;
}

export interface UploadResponse {
  dataset_id: string;
  added: number;
  received: number;
  dropped_empty_text: number;
  dropped_bad_date: number;
  dropped_duplicates: number;
  invalid_ratings: number;
}

export interface Review {
  review_id: string;
  text: string;
  date: string;
  rating: number | null;
  source: string;
  origin: Origin;
  score: number;
  sentiment: Sentiment;
  strength: number;
  topics: string[];
}

export interface ReviewPage {
  items: Review[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface Analytics {
  total: number;
  average_rating: number | null;
  rated_reviews: number;
  date_range: { start: string | null; end: string | null };
  distribution: { sentiment: Sentiment; count: number; share: number }[];
  trend: { date: string; mean: number; count: number }[];
  trend_summary: {
    direction: 'improving' | 'declining' | 'stable' | 'insufficient_data';
    delta: number | null;
    recent_mean: number | null;
    previous_mean: number | null;
  };
  issues: {
    issue: string;
    frequency: number;
    severity: number;
    severity_label: 'High' | 'Medium' | 'Low';
    avg_intensity: number;
    share_of_negative: number;
    priority: number;
  }[];
  feature_requests: {
    count: number;
    examples: { text: string; date: string; source: string; rating: number | null }[];
  };
  provenance: { by_origin: Record<string, number>; by_source: Record<string, number>; includes_synthetic: boolean };
  sentiment_note: string;
}

export interface Summary {
  ai_generated: boolean;
  provider: 'groq' | 'rule-based';
  model: string | null;
  headline: string;
  themes: string[];
  recommendations: string[];
  verified_facts: Record<string, unknown>;
  disclaimer: string;
  injection_signals: number;
  warning: string | null;
}

export interface Filters {
  sources: string[];
  sentiments: Sentiment[];
  dateFrom: string;
  dateTo: string;
  ratingMin: number;
  ratingMax: number;
  q: string;
}

export const EMPTY_FILTERS: Filters = {
  sources: [],
  sentiments: [],
  dateFrom: '',
  dateTo: '',
  ratingMin: 1,
  ratingMax: 5,
  q: '',
};
