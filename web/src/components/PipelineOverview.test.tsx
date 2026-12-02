import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { PipelineOverview } from './PipelineOverview';
import type { Analytics, DatasetMeta } from '@/lib/types';

vi.mock('@/lib/api', () => ({
  api: { summary: vi.fn(), exportUrl: (_id: string, kind: string) => `/backend/${kind}` },
}));

const analytics = (synthetic = false): Analytics => ({
  total: 4, average_rating: 3, rated_reviews: 4,
  date_range: { start: '2026-01-01', end: '2026-01-04' },
  distribution: [
    { sentiment: 'Positive', count: 1, share: .25 }, { sentiment: 'Neutral', count: 1, share: .25 }, { sentiment: 'Negative', count: 2, share: .5 },
  ],
  trend: [{ date: '2026-01-01', mean: .2, count: 4 }],
  trend_summary: { direction: 'insufficient_data', delta: null, recent_mean: null, previous_mean: null },
  issues: [{ issue: 'Bugs', frequency: 2, severity: 2.5, severity_label: 'Medium', avg_intensity: .7, share_of_negative: 1, priority: 3.5 }],
  feature_requests: { count: 0, examples: [] },
  provenance: { by_origin: synthetic ? { synthetic: 4 } : { live: 4 }, by_source: { 'Google Play': 4 }, includes_synthetic: synthetic },
  sentiment_note: 'Sentiment score',
});
const meta: DatasetMeta = { id: 'a'.repeat(32), label: 'live', created_at: '', updated_at: '', review_count: 4,
  app: { name: 'Example', developer: '', store: 'Google Play', app_id: '', icon: '', rating: null, store_url: '', synthetic: false } };
const props = (data = analytics()) => ({
  analytics: data, meta, datasetId: meta.id,
  filters: { sources: [], sentiments: [], dateFrom: '', dateTo: '', ratingMin: 1, ratingMax: 5, q: '' },
  sources: [], validation: null,
});

describe('pipeline insight cards', () => {
  beforeEach(() => { vi.restoreAllMocks(); });

  it('shows data-backed source, trend, issue, and priority values', () => {
    render(<PipelineOverview {...props()}/>);
    expect(screen.getByRole('heading', { name: 'Google Play' }).closest('article')).toHaveTextContent('4 reviews');
    expect(screen.getByRole('heading', { name: 'Sentiment trend' })).toBeInTheDocument();
    expect(screen.getAllByText('Bugs').length).toBeGreaterThan(0);
    expect(screen.getByText(/Priority 3\.50/)).toBeInTheDocument();
    expect(screen.getAllByText(/insufficient data/i).length).toBeGreaterThan(0);
  });

  it('labels synthetic data persistently and provides empty issue state', () => {
    const data = analytics(true); data.issues = [];
    render(<PipelineOverview {...props(data)}/>);
    expect(screen.getAllByText(/Synthetic demo data/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/No detected issues in this category/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Origin not available per source/i).length).toBeGreaterThan(0);
  });

  it('shows source errors with the returned message', () => {
    render(<PipelineOverview {...props()} sources={[{ source: 'Google Play', status: 'failed', count: 0, origin: null, message: 'Store request failed' }]}/>);
    expect(screen.getByText(/Store request failed/)).toBeInTheDocument();
    expect(screen.getByText(/Failed/)).toBeInTheDocument();
  });

  it('reports export loading and failure states accessibly', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('offline'));
    render(<PipelineOverview {...props()}/>);
    fireEvent.click(screen.getByRole('button', { name: /Generate PDF/i }));
    expect(screen.getByRole('button', { name: /Generating PDF/i })).toBeDisabled();
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(/Could not generate the export/i));
  });
});
