'use client';

import Link from 'next/link';
import Image from 'next/image';
import { useState } from 'react';
import { api } from '@/lib/api';
import { describeDirection, ORIGIN_LABEL } from '@/lib/format';
import type { Analytics, DatasetMeta, Filters, SourceStatus, Summary, UploadResponse } from '@/lib/types';
import { AiSummary } from './AiSummary';
import { TrendChart } from './TrendChart';

type Props = {
  analytics: Analytics;
  meta: DatasetMeta | null;
  datasetId: string;
  filters: Filters;
  sources: SourceStatus[];
  validation: UploadResponse | null;
};

const CATEGORIES = ['Bugs', 'Performance', 'Payments', 'Login', 'Connectivity', 'Usability', 'Feature request'];
const STATUS_TEXT = { ok: '✓ Collected', empty: '○ Empty', failed: '⚠ Failed' };

function CardMenu({ rows, filename, tableId }: { rows: string; filename: string; tableId: string }) {
  const [open, setOpen] = useState(false);
  return <div className="card-menu"><button className="icon-button" aria-label="Card options" aria-expanded={open} onClick={() => setOpen(!open)}>⋮</button>
    {open && <div className="card-menu-pop"><button onClick={() => { const table = document.getElementById(tableId)?.querySelector('details'); if (table instanceof HTMLDetailsElement) table.open = true; setOpen(false); }}>View data table</button><a href={`data:text/csv;charset=utf-8,${encodeURIComponent(rows)}`} download={filename}>Download CSV</a></div>}
  </div>;
}

export function PipelineOverview({ analytics, meta, datasetId, filters, sources, validation }: Props) {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [summaryState, setSummaryState] = useState<'idle' | 'loading' | 'error'>('idle');
  const [exportState, setExportState] = useState<'idle' | 'loading' | 'success' | 'error'>('idle');
  const [category, setCategory] = useState('');
  const allIssueRows = [...analytics.issues, ...(analytics.feature_requests.count ? [{ issue: 'Feature request', frequency: analytics.feature_requests.count }] : [])];
  const issueRows = allIssueRows.filter((issue) => !category || issue.issue === category);
  const sourceNames = ['Google Play', 'Apple App Store', 'CSV', 'Synthetic demo'];
  const sourceCount = (source: string) => analytics.provenance.by_source[source] ?? 0;
  const sourceStatus = (source: string) => sources.find((item) => item.source === source);
  const liveOrigins = new Map(sources.map((item) => [item.source, item.origin]));
  const sentimentSummary = analytics.distribution.map((item) => `${item.sentiment}: ${item.count}`).join(', ');
  const issueCsv = ['Issue,Frequency,Severity,Priority', ...analytics.issues.map((i) => `${i.issue},${i.frequency},${i.severity_label},${i.priority}`)].join('\n');

  async function createSummary() {
    setSummaryState('loading');
    try { setSummary(await api.summary(datasetId, filters)); setSummaryState('idle'); }
    catch { setSummaryState('error'); }
  }

  async function download(kind: 'report.pdf' | 'export.csv', filename: string) {
    setExportState('loading');
    try {
      const response = await fetch(api.exportUrl(datasetId, kind, filters));
      if (!response.ok) throw new Error('Export failed');
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a'); anchor.href = url; anchor.download = filename; anchor.click(); URL.revokeObjectURL(url);
      setExportState('success');
    } catch { setExportState('error'); }
  }

  return <div className="stack pipeline-page">
    {analytics.provenance.includes_synthetic && <div className="banner warn" role="status"><strong>Synthetic demo data.</strong> This data is generated and does not describe a real application.</div>}
    <section className="pipeline-banner" aria-label="Signal analysis pipeline">
      <div className="pipeline-brand"><Image src="/logo.svg" alt="" width={42} height={42}/><div><h1>Signal 2.0</h1><p className="muted">Multi-Source Feedback Intelligence</p></div></div>
      {process.env.NEXT_PUBLIC_DASHBOARD_URL && <a className="badge info" href={process.env.NEXT_PUBLIC_DASHBOARD_URL} target="_blank" rel="noopener noreferrer">Streamlit dashboard ↗</a>}
      <p className="pipeline-flow sr-only">Sources provide reviews to the Feedback Aggregation and Analysis Engine, which produces sentiment trends, recurring issues, and priority rankings.</p>
    </section>
    <div className="pipeline-grid">
      <svg className="flow-connectors" viewBox="0 0 1000 700" preserveAspectRatio="none" aria-hidden="true"><defs><marker id="pipeline-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="var(--outline)"/></marker></defs><path className="flow-line" d="M255 95 C300 95 300 180 350 205"/><path className="flow-line" d="M255 255 C300 255 300 255 350 255"/><path className="flow-line" d="M255 415 C300 415 300 330 350 305"/><path className="flow-line" d="M610 255 C650 255 640 120 690 120"/><path className="flow-line" d="M610 255 H690"/><path className="flow-line" d="M610 255 C650 255 640 390 690 390"/></svg>
      <section className="pipeline-column" aria-labelledby="sources-title">
        <h2 id="sources-title">Sources</h2>
        {sourceNames.map((name) => {
          const status = sourceStatus(name);
          const count = sourceCount(name);
          const origin = liveOrigins.get(name) ?? (name === 'Synthetic demo' && meta?.label === 'synthetic' ? 'synthetic' : name === 'CSV' && meta?.label === 'upload' ? 'upload' : null);
          const label = status ? STATUS_TEXT[status.status] : count ? '✓ In dataset' : '○ Empty';
          return <article className="pipeline-card source-card" key={name}>
            <span aria-hidden="true" className="source-glyph">{name === 'Google Play' ? 'G' : name === 'Apple App Store' ? 'A' : name === 'CSV' ? '▤' : '✦'}</span>
            <div className="source-copy"><h3>{name}</h3><p>{label} · {count || status?.count || 0} reviews</p>
              {origin ? <span className="badge info">{ORIGIN_LABEL[origin]}</span> : <span className="muted small">Origin not available per source</span>}
              {analytics.provenance.includes_synthetic && <span className="badge warn">Synthetic demo data</span>}
              {status?.message && <p className="source-error" role="status">{status.message}</p>}
            </div>
          </article>;
        })}
      </section>
      <section className="engine-column" aria-labelledby="engine-title">
        <div className="engine-card">
          <svg className="engine-icon" viewBox="0 0 64 64" role="img" aria-label="Analysis engine"><rect x="15" y="15" width="34" height="34" rx="8" fill="none" stroke="currentColor" strokeWidth="3"/><path d="M25 32h14M32 25v14M8 22h7m-7 10h7m-7 10h7m34-20h7m-7 10h7m-7 10h7M22 8v7m10-7v7m10-7v7M22 49v7m10-7v7m10-7v7" stroke="currentColor" strokeWidth="3" strokeLinecap="round"/></svg>
          <h2 id="engine-title">Feedback Aggregation &amp; Analysis Engine</h2>
          <p className="muted">Shared Signal API · one analysis for both dashboards</p>
          <div className="engine-stats"><div><strong>{analytics.total.toLocaleString()}</strong><span>Reviews collected</span></div>
            <div><strong>{validation?.dropped_duplicates.toLocaleString() ?? '—'}</strong><span>Duplicates removed{!validation && ' (upload report unavailable)'}</span></div>
            <div><strong>{validation ? (validation.dropped_empty_text + validation.dropped_bad_date).toLocaleString() : '—'}</strong><span>Invalid upload rows dropped</span></div></div>
          <p className="muted small">The API does not expose a validation report for store collection; upload validation figures appear after CSV import.</p>
          {validation && <p className="muted small">Invalid rating values normalized: {validation.invalid_ratings.toLocaleString()}.</p>}
          {analytics.provenance.includes_synthetic && <span className="badge warn">Synthetic demo data</span>}
        </div>
        <div className="flow-arrow" aria-hidden="true">↓</div>
        <div className="flow-targets" aria-hidden="true"><span>Sentiment</span><span>Issues</span><span>Priority</span></div>
      </section>
      <section className="insights-column" aria-label="Feedback insights">
        <article className="pipeline-card insight-card mint" id="trend-table-card">
          <div className="card-heading"><div><h2>Sentiment trend</h2><p className="muted small">On-demand collection · {sentimentSummary || 'No distribution'}</p></div><CardMenu rows={['Date,Mean score,Reviews', ...analytics.trend.map(t => `${t.date},${t.mean},${t.count}`)].join('\n')} filename="sentiment-trend.csv" tableId="trend-table-card"/></div>
          <div className="legend" aria-label="Sentiment distribution legend"><span>＋ Positive · {analytics.distribution.find(d => d.sentiment === 'Positive')?.count ?? 0}</span><span>○ Neutral · {analytics.distribution.find(d => d.sentiment === 'Neutral')?.count ?? 0}</span><span>− Negative · {analytics.distribution.find(d => d.sentiment === 'Negative')?.count ?? 0}</span></div>
          {analytics.provenance.includes_synthetic && <span className="badge warn">Synthetic demo data</span>}
          <TrendChart trend={analytics.trend} summary={analytics.trend_summary} compact/>
          <p className="muted small">Week over week: {analytics.trend_summary.direction === 'insufficient_data' ? 'Insufficient data' : describeDirection(analytics.trend_summary.direction, analytics.trend_summary.delta)}</p>
        </article>
        <article className="pipeline-card insight-card blue" id="issue-table-card">
          <div className="card-heading"><div><h2>Recurring issues</h2><p className="muted small">Detected categories · select one to filter issues</p></div><CardMenu rows={issueCsv} filename="recurring-issues.csv" tableId="issue-table-card"/></div>
          <div className="category-chips" aria-label="Filter issue categories">{CATEGORIES.map((item) => <button key={item} className="chip" aria-pressed={category === item} onClick={() => setCategory(category === item ? '' : item)}>{item}</button>)}</div>
          {analytics.provenance.includes_synthetic && <span className="badge warn">Synthetic demo data</span>}
          {issueRows.length ? <div className="issue-bars" aria-label="Issue frequency bar chart">{issueRows.map((item) => <div className="issue-bar-row" key={item.issue}><span>{item.issue}</span><span className="issue-bar-track"><span style={{ width: `${Math.max(4, item.frequency / Math.max(...issueRows.map(i => i.frequency)) * 100)}%` }}/></span><strong>{item.frequency}</strong></div>)}</div> : <p className="muted">No detected issues in this category.</p>}
          <details><summary>View data table</summary><table><caption className="sr-only">Recurring issue frequency</caption><thead><tr><th scope="col">Category</th><th scope="col">Mentions</th></tr></thead><tbody>{issueRows.map(i => <tr key={i.issue}><th scope="row">{i.issue}</th><td>{i.frequency}</td></tr>)}</tbody></table></details>
          {category && <Link href={`/reviews?topic=${encodeURIComponent(category)}`}>View matching reviews</Link>}
        </article>
        <article className="pipeline-card insight-card lavender" id="priority-table-card">
          <div className="card-heading"><div><h2>Priority ranking</h2><p className="muted small">Severity · issue frequency and priority score</p></div><CardMenu rows={['Issue,Severity,Mentions,Priority', ...analytics.issues.map(i => `${i.issue},${i.severity_label},${i.frequency},${i.priority}`)].join('\n')} filename="priority-ranking.csv" tableId="priority-table-card"/></div>
          {(['High', 'Medium', 'Low'] as const).map(level => {
            const rows = analytics.issues.filter(i => i.severity_label === level);
            return <details className="priority-group" key={level}><summary><span className={`badge ${level === 'High' ? 'neg' : level === 'Medium' ? 'warn' : 'neu'}`}>{level === 'High' ? '▲' : level === 'Medium' ? '◆' : '●'} {level}</span> · {rows.length} issues</summary>{rows.map(i => <div className="priority-row" key={i.issue}><strong>{i.issue}</strong><span>{i.frequency} mentions</span><span>Priority {i.priority.toFixed(2)}</span></div>)}</details>;
          })}
          {analytics.provenance.includes_synthetic && <span className="badge warn">Synthetic demo data</span>}
          <details><summary>View data table</summary><table><caption className="sr-only">Priority ranking</caption><thead><tr><th scope="col">Issue</th><th scope="col">Severity</th><th scope="col">Mentions</th><th scope="col">Priority</th></tr></thead><tbody>{analytics.issues.map(i => <tr key={i.issue}><th scope="row">{i.issue}</th><td>{i.severity_label}</td><td>{i.frequency}</td><td>{i.priority.toFixed(2)}</td></tr>)}</tbody></table></details>
          <p className="muted small">Priority is a triage aid: severity weight × summed negative sentiment intensity.</p>
        </article>
      </section>
    </div>
    <section className="pipeline-card report-panel lavender">
      <div><h2>Weekly Insight Report</h2><p className="muted">PDF and CSV use the filters selected above.</p></div>
      <div className="row"><button className="btn primary" onClick={() => download('report.pdf','signal-weekly-report.pdf')} disabled={exportState === 'loading'}>▧ {exportState === 'loading' ? 'Generating PDF…' : 'Generate PDF'}</button><button className="btn" onClick={() => download('export.csv','signal-feedback.csv')} disabled={exportState === 'loading'}>Download CSV</button><button className="btn" onClick={createSummary} disabled={summaryState === 'loading'}>{summaryState === 'loading' ? 'Generating summary…' : 'Generate insight summary'}</button></div>
      {analytics.provenance.includes_synthetic && <span className="badge warn">Synthetic demo data · PDF includes this disclosure</span>}
      {exportState === 'success' && <p className="banner success" role="status">Report downloaded successfully.</p>}{exportState === 'error' && <p className="banner error" role="alert">Could not generate the export. Please try again.</p>}
      {summaryState === 'error' && <p className="banner error" role="alert">Could not generate the summary. Please try again.</p>}
      {summary && <AiSummary summary={summary}/>}
    </section>
    <details className="stack"><summary>Add more feedback to this analysis</summary><Link href="/">Return to source collection</Link></details>
  </div>;
}
