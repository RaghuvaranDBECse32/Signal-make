'use client';

import { useState } from 'react';
import Image from 'next/image';
import { AppFinder } from '@/components/AppFinder';
import { PipelineOverview } from '@/components/PipelineOverview';
import { EmptyState, ErrorState, LoadingState } from '@/components/States';
import { useDataset } from '@/lib/dataset-context';
import { useAnalytics } from '@/lib/use-analytics';
import type { SourceStatus, UploadResponse } from '@/lib/types';

function Dashboard({ datasetId, sources, validation }: { datasetId: string; sources: SourceStatus[]; validation: UploadResponse | null }) {
  const { filters, meta, setDatasetId, setFilters } = useDataset();
  const state = useAnalytics(datasetId, filters);
  return (
    <>
      <div className="row" style={{ justifyContent: 'space-between', alignItems: 'center' }}><p className="muted">{meta?.app.name || 'Your feedback'}{meta?.app.developer ? ` · ${meta.app.developer}` : ''}</p><button type="button" className="btn" onClick={() => setDatasetId(null)}>Start a new analysis</button></div>
      <details className="stack"><summary>Filters · Date range, source, sentiment, rating</summary><div className="card stack"><FilterControls onChange={setFilters}/></div></details>
      {state.status === 'loading' && <LoadingState label="Analysing feedback…" />}
      {state.status === 'error' && <ErrorState message={state.message} />}
      {state.status === 'ready' && state.data.total === 0 && (
        <div className="card"><EmptyState title="No reviews match these filters">Widen the date or rating range, select more sources or sentiments, or clear the search text.</EmptyState></div>
      )}
      {state.status === 'ready' && state.data.total > 0 && (
        <PipelineOverview analytics={state.data} meta={meta} datasetId={datasetId} filters={filters} sources={sources} validation={validation}/>
      )}
    </>
  );
}

export default function OverviewPage() {
  const { datasetId, ready } = useDataset();
  const [sources, setSources] = useState<SourceStatus[]>([]);
  const [validation, setValidation] = useState<UploadResponse | null>(null);
  if (!ready) return <LoadingState />;
  if (datasetId) return <Dashboard datasetId={datasetId} sources={sources} validation={validation}/>;
  return (
    <>
      <section className="pipeline-banner" aria-label="Signal analysis pipeline">
        <div className="pipeline-brand"><Image src="/logo.svg" alt="" width={42} height={42}/><div><h1>Signal 2.0</h1><p className="muted">Multi-Source Feedback Intelligence</p></div></div>
        {process.env.NEXT_PUBLIC_DASHBOARD_URL && <a className="badge info" href={process.env.NEXT_PUBLIC_DASHBOARD_URL} target="_blank" rel="noopener noreferrer">Streamlit dashboard ↗</a>}
      </section>
      <section className="hero">
        <h1>Every review, made meaningful.</h1>
        <p>Find your app, bring Google Play, App Store and survey feedback together, and see what customers want you to fix first.</p>
      </section>
      <AppFinder onSources={setSources} onValidation={setValidation}/>
    </>
  );
}

function FilterControls({ onChange }: { onChange: (f: import('@/lib/types').Filters) => void }) {
  const { filters } = useDataset();
  const set = (patch: Partial<typeof filters>) => onChange({ ...filters, ...patch });
  return <div className="row filter-controls">
    <label>From<input type="date" value={filters.dateFrom} onChange={e => set({ dateFrom: e.target.value })}/></label>
    <label>To<input type="date" value={filters.dateTo} onChange={e => set({ dateTo: e.target.value })}/></label>
    <label>Source<select value={filters.sources[0] ?? ''} onChange={e => set({ sources: e.target.value ? [e.target.value] : [] })}><option value="">All sources</option>{['Google Play','Apple App Store','CSV','Synthetic demo'].map(s => <option key={s}>{s}</option>)}</select></label>
    <label>Sentiment<select value={filters.sentiments[0] ?? ''} onChange={e => set({ sentiments: e.target.value ? [e.target.value as import('@/lib/types').Sentiment] : [] })}><option value="">All sentiments</option>{['Positive','Neutral','Negative'].map(s => <option key={s}>{s}</option>)}</select></label>
    <label>Rating<select value={`${filters.ratingMin}-${filters.ratingMax}`} onChange={e => { const [ratingMin, ratingMax] = e.target.value.split('-').map(Number); set({ ratingMin, ratingMax }); }}><option value="1-5">All ratings</option>{[1,2,3,4,5].map(n => <option key={n} value={`${n}-${n}`}>{n} star{n > 1 ? 's' : ''}</option>)}</select></label>
  </div>;
}
