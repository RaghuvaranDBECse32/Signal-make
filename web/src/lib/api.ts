import type {
  Analytics,
  AppInfo,
  CollectResponse,
  DatasetMeta,
  Filters,
  ReviewPage,
  SearchResponse,
  SourceStatus,
  Summary,
  UploadResponse,
} from './types';

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly sources?: SourceStatus[],
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

/** All calls go through the same-origin /backend proxy (see next.config.mjs). */
export function apiUrl(path: string): string {
  const origin = typeof window === 'undefined' ? 'http://localhost:3000' : window.location.origin;
  return `${origin}/backend${path}`;
}

export function filterQuery(f: Filters): string {
  const p = new URLSearchParams();
  f.sources.forEach((s) => p.append('sources', s));
  f.sentiments.forEach((s) => p.append('sentiments', s));
  if (f.dateFrom) p.set('date_from', f.dateFrom);
  if (f.dateTo) p.set('date_to', f.dateTo);
  if (f.ratingMin !== 1) p.set('rating_min', String(f.ratingMin));
  if (f.ratingMax !== 5) p.set('rating_max', String(f.ratingMax));
  if (f.q.trim()) p.set('q', f.q.trim());
  return p.toString();
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(apiUrl(path), init);
  } catch {
    throw new ApiError('Cannot reach the Signal backend. Check your connection and try again.', 0);
  }
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    let sources: SourceStatus[] | undefined;
    try {
      const body = await response.json();
      message = body?.error?.message ?? message;
      sources = body?.sources;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(message, response.status, sources);
  }
  return (await response.json()) as T;
}

const json = (body: unknown): RequestInit => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
});

const withFilters = (path: string, f: Filters, extra: Record<string, string> = {}) => {
  const q = new URLSearchParams(filterQuery(f));
  Object.entries(extra).forEach(([k, v]) => q.set(k, v));
  const s = q.toString();
  return s ? `${path}?${s}` : path;
};

export const api = {
  search: (q: string, country: string, signal?: AbortSignal) =>
    request<SearchResponse>(`/api/v1/apps/search?${new URLSearchParams({ q, country })}`, { signal }),
  collect: (body: {
    google_app_id?: string | null;
    apple_app_id?: string | null;
    country: string;
    limit: number;
    dataset_id?: string | null;
    app?: Partial<AppInfo> | null;
  }) => request<CollectResponse>('/api/v1/datasets/collect', json(body)),
  demo: () => request<DatasetMeta>('/api/v1/datasets/demo', { method: 'POST' }),
  upload: (file: File, datasetId?: string | null) => {
    const form = new FormData();
    form.append('file', file);
    if (datasetId) form.append('dataset_id', datasetId);
    return request<UploadResponse>('/api/v1/datasets/upload', { method: 'POST', body: form });
  },
  dataset: (id: string) => request<DatasetMeta>(`/api/v1/datasets/${id}`),
  analytics: (id: string, f: Filters, signal?: AbortSignal) =>
    request<Analytics>(withFilters(`/api/v1/datasets/${id}/analytics`, f), { signal }),
  reviews: (id: string, f: Filters, page: number, sort: string, signal?: AbortSignal) =>
    request<ReviewPage>(
      withFilters(`/api/v1/datasets/${id}/reviews`, f, { page: String(page), page_size: '20', sort }),
      { signal },
    ),
  summary: (id: string, f: Filters) =>
    request<Summary>(withFilters(`/api/v1/datasets/${id}/summary`, f), { method: 'POST' }),
  exportUrl: (id: string, kind: 'report.pdf' | 'export.csv', f: Filters) =>
    `/backend${withFilters(`/api/v1/datasets/${id}/${kind}`, f)}`,
};
