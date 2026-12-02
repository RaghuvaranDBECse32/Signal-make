'use client';

import { useState } from 'react';
import { api } from '@/lib/api';
import { useRemote } from '@/lib/use-remote';
import type { Filters } from '@/lib/types';
import { OriginBadge, SentimentBadge } from './Badges';
import { EmptyState, ErrorState, LoadingState } from './States';

const SORTS: [string, string][] = [['newest', 'Newest first'], ['oldest', 'Oldest first'], ['most_negative', 'Most negative'], ['most_positive', 'Most positive']];

export function ReviewsTable({ datasetId, filters, topic = '' }: { datasetId: string; filters: Filters; topic?: string }) {
  const [page, setPage] = useState(1);
  const [sort, setSort] = useState('newest');
  const filterKey = JSON.stringify(filters);
  const [lastKey, setLastKey] = useState(filterKey);
  if (lastKey !== filterKey) {
    setLastKey(filterKey);
    setPage(1);
  }
  const state = useRemote((signal) => api.reviews(datasetId, filters, page, sort, signal), [datasetId, filterKey, page, sort]);
  const visibleItems = state.status === 'ready' ? state.data.items.filter((review) => !topic || review.topics.includes(topic)) : [];

  return (
    <section className="card stack" aria-labelledby="rev-h">
      <div className="row" style={{ justifyContent: 'space-between', alignItems: 'end' }}>
        <h2 id="rev-h">Review explorer</h2>
        <label>Sort by
          <select value={sort} onChange={(e) => { setSort(e.target.value); setPage(1); }}>
            {SORTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </label>
      </div>
      <p className="muted small">Strength is the VADER component for the assigned label — it is not calibrated confidence or a probability.</p>
      {state.status === 'loading' && <LoadingState label="Loading reviews…" />}
      {state.status === 'error' && <ErrorState message={state.message} />}
      {state.status === 'ready' && state.data.total === 0 && (
        <EmptyState title="No reviews match these filters">Widen the date or rating range, or clear the search text.</EmptyState>
      )}
      {state.status === 'ready' && state.data.total > 0 && (
        <>
          {topic && <p className="banner" role="status">Topic filter: {topic}. Matching topics are shown from the current API page; use pagination to inspect more reviews.</p>}
          {topic && visibleItems.length === 0 && <p className="muted">No reviews in this page match this topic.</p>}
          <div className="table-wrap">
            <table>
              <caption className="sr-only">Reviews, page {state.data.page} of {state.data.pages}</caption>
              <thead>
                <tr>
                  <th scope="col">Date</th><th scope="col">Source</th><th scope="col" className="num">Rating</th>
                  <th scope="col">Sentiment</th><th scope="col">Review</th><th scope="col">Topics</th>
                </tr>
              </thead>
              <tbody>
                {visibleItems.map((r) => (
                  <tr key={r.review_id}>
                    <td style={{ whiteSpace: 'nowrap' }}>{r.date}</td>
                    <td>{r.source}<br /><OriginBadge origin={r.origin} /></td>
                    <td className="num">{r.rating ?? '—'}</td>
                    <td><SentimentBadge sentiment={r.sentiment} /><br /><span className="muted small">score {r.score.toFixed(2)} · strength {Math.round(r.strength * 100)}%</span></td>
                    <td style={{ minWidth: 240 }}>{r.text}</td>
                    <td>{r.topics.join(', ') || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <nav className="pager" aria-label="Review pages">
            <span className="muted" aria-live="polite">{state.data.total.toLocaleString()} reviews · page {state.data.page} of {state.data.pages}</span>
            <span className="row">
              <button type="button" className="btn" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous page</button>
              <button type="button" className="btn" disabled={page >= state.data.pages} onClick={() => setPage(page + 1)}>Next page</button>
            </span>
          </nav>
        </>
      )}
    </section>
  );
}
