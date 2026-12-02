import { describeDirection } from '@/lib/format';
import type { Analytics } from '@/lib/types';

const W = 600, H = 220, PAD = { l: 40, r: 12, t: 12, b: 28 };

export function TrendChart({ trend, summary, compact = false }: { trend: Analytics['trend']; summary: Analytics['trend_summary']; compact?: boolean }) {
  const innerW = W - PAD.l - PAD.r, innerH = H - PAD.t - PAD.b;
  const x = (i: number) => PAD.l + (trend.length <= 1 ? innerW / 2 : (i / (trend.length - 1)) * innerW);
  const y = (v: number) => PAD.t + ((1 - v) / 2) * innerH; // scores run -1..+1
  const path = trend.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.mean).toFixed(1)}`).join(' ');
  const first = trend[0], last = trend[trend.length - 1];
  const label = first && last
    ? `Daily average sentiment from ${first.date} to ${last.date}. First ${first.mean.toFixed(2)}, latest ${last.mean.toFixed(2)}. Direction: ${describeDirection(summary.direction, summary.delta)}.`
    : 'No trend data';
  return (
    <section className={`card stack${compact ? ' trend-embedded' : ''}`} aria-labelledby={compact ? undefined : 'trend-h'}>
      {!compact && <h2 id="trend-h">Daily sentiment trend</h2>}
      <svg className="chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label}>
        <title>Daily sentiment trend</title>
        {[-1, 0, 1].map((t) => (
          <g key={t}>
            <line x1={PAD.l} x2={W - PAD.r} y1={y(t)} y2={y(t)} stroke="var(--outline-soft)" strokeDasharray={t === 0 ? '0' : '4 4'} />
            <text x={PAD.l - 6} y={y(t) + 4} textAnchor="end">{t > 0 ? `+${t}` : t}</text>
          </g>
        ))}
        <path d={path} fill="none" stroke="var(--primary)" strokeWidth={3} strokeLinejoin="round" />
        {trend.map((p, i) => <circle key={p.date} cx={x(i)} cy={y(p.mean)} r={trend.length > 40 ? 0 : 3.5} fill="var(--primary)" />)}
        {first && <text x={PAD.l} y={H - 8}>{first.date}</text>}
        {last && trend.length > 1 && <text x={W - PAD.r} y={H - 8} textAnchor="end">{last.date}</text>}
      </svg>
      {!compact && <p className="muted small">Week-over-week: {describeDirection(summary.direction, summary.delta)}. Scores: −1 very negative, +1 very positive.</p>}
      <details>
        <summary>View data table</summary>
        <div className="table-wrap">
          <table>
            <caption className="sr-only">Daily average sentiment</caption>
            <thead><tr><th scope="col">Date</th><th scope="col" className="num">Average score</th><th scope="col" className="num">Reviews</th></tr></thead>
            <tbody>
              {trend.map((p) => <tr key={p.date}><th scope="row">{p.date}</th><td className="num">{p.mean.toFixed(2)}</td><td className="num">{p.count}</td></tr>)}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
