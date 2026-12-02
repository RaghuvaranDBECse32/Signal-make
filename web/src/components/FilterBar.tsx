'use client';

import { useEffect, useState } from 'react';
import { EMPTY_FILTERS, type Filters, type Sentiment } from '@/lib/types';

export const ALL_SOURCES = ['Google Play', 'Apple App Store', 'CSV', 'Synthetic demo'];
const SENTIMENTS: Sentiment[] = ['Positive', 'Neutral', 'Negative'];

function toggle<T>(list: T[], item: T): T[] {
  return list.includes(item) ? list.filter((x) => x !== item) : [...list, item];
}

export function FilterBar({ filters, onChange }: { filters: Filters; onChange: (f: Filters) => void }) {
  const [text, setText] = useState(filters.q);
  useEffect(() => setText(filters.q), [filters.q]);
  useEffect(() => {
    if (text === filters.q) return;
    const t = setTimeout(() => onChange({ ...filters, q: text }), 300);
    return () => clearTimeout(t);
  }, [text, filters, onChange]);

  const active =
    filters.sources.length + filters.sentiments.length + (filters.dateFrom ? 1 : 0) + (filters.dateTo ? 1 : 0) +
    (filters.ratingMin !== 1 || filters.ratingMax !== 5 ? 1 : 0) + (filters.q ? 1 : 0);

  return (
    <form className="card stack" aria-label="Filter feedback" onSubmit={(e) => e.preventDefault()}>
      <div className="row" style={{ justifyContent: 'space-between', alignItems: 'center' }}>
        <h2>Filters</h2>
        <button type="button" className="btn" onClick={() => onChange(EMPTY_FILTERS)} disabled={active === 0}>
          Clear filters{active ? ` (${active})` : ''}
        </button>
      </div>
      <div className="row">
        <fieldset>
          <legend>Source</legend>
          <div className="checks">
            {ALL_SOURCES.map((s) => (
              <label key={s}>
                <input type="checkbox" checked={filters.sources.includes(s)} onChange={() => onChange({ ...filters, sources: toggle(filters.sources, s) })} />
                {s}
              </label>
            ))}
          </div>
        </fieldset>
        <fieldset>
          <legend>Sentiment</legend>
          <div className="checks">
            {SENTIMENTS.map((s) => (
              <label key={s}>
                <input type="checkbox" checked={filters.sentiments.includes(s)} onChange={() => onChange({ ...filters, sentiments: toggle(filters.sentiments, s) })} />
                {s}
              </label>
            ))}
          </div>
        </fieldset>
      </div>
      <div className="row">
        <label>From<input type="date" value={filters.dateFrom} max={filters.dateTo || undefined} onChange={(e) => onChange({ ...filters, dateFrom: e.target.value })} /></label>
        <label>To<input type="date" value={filters.dateTo} min={filters.dateFrom || undefined} onChange={(e) => onChange({ ...filters, dateTo: e.target.value })} /></label>
        <label>Min rating
          <select value={filters.ratingMin} onChange={(e) => onChange({ ...filters, ratingMin: Math.min(Number(e.target.value), filters.ratingMax) })}>
            {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </label>
        <label>Max rating
          <select value={filters.ratingMax} onChange={(e) => onChange({ ...filters, ratingMax: Math.max(Number(e.target.value), filters.ratingMin) })}>
            {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </label>
        <label style={{ flex: 1, minWidth: 200 }}>Search review text
          <input type="search" value={text} maxLength={100} onChange={(e) => setText(e.target.value)} placeholder="crash, refund, login…" />
        </label>
      </div>
      <p className="muted small">Leaving a group empty includes everything. Reviews without a rating stay visible when filtering by rating.</p>
    </form>
  );
}
