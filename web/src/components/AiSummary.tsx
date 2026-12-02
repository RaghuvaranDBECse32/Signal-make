import type { Summary } from '@/lib/types';

export function AiSummary({ summary }: { summary: Summary }) {
  return (
    <section className="card stack" aria-labelledby="sum-h">
      <div className="row" style={{ alignItems: 'center' }}>
        <h2 id="sum-h">Executive summary</h2>
        <span className={`badge ${summary.ai_generated ? 'info' : 'neu'}`}>
          {summary.ai_generated ? `AI-generated · ${summary.model}` : 'Rule-based (no AI)'}
        </span>
      </div>
      {summary.warning && <div className="banner warn" role="status">{summary.warning}</div>}
      <p><strong>{summary.headline}</strong></p>
      {summary.themes.length > 0 && <p className="muted">Themes: {summary.themes.join(', ')}</p>}
      {summary.recommendations.length > 0 && (
        <div>
          <h3>{summary.ai_generated ? 'AI-suggested actions (interpretation)' : 'Suggested actions (rule-based)'}</h3>
          <ul>{summary.recommendations.map((r) => <li key={r}>{r}</li>)}</ul>
        </div>
      )}
      <details>
        <summary>Verified facts (computed from the data)</summary>
        <pre className="small" style={{ overflowX: 'auto' }}>{JSON.stringify(summary.verified_facts, null, 2)}</pre>
      </details>
      <p className="muted small">{summary.disclaimer}</p>
    </section>
  );
}
