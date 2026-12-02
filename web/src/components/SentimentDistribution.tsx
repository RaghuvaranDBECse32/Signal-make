import { pct } from '@/lib/format';
import type { Analytics } from '@/lib/types';

const COLOR = { Positive: 'var(--pos)', Neutral: 'var(--neu)', Negative: 'var(--neg)' } as const;

export function SentimentDistribution({ data }: { data: Analytics['distribution'] }) {
  const total = data.reduce((n, d) => n + d.count, 0);
  const summary = data.map((d) => `${d.sentiment} ${d.count} (${pct(d.share)})`).join(', ');
  let x = 0;
  return (
    <section className="card stack" aria-labelledby="dist-h">
      <h2 id="dist-h">Sentiment distribution</h2>
      <svg className="chart" viewBox="0 0 400 44" role="img" aria-label={`Sentiment distribution of ${total} reviews: ${summary}`}>
        <title>Sentiment distribution</title>
        <desc>{summary}</desc>
        {total > 0 &&
          data.map((d) => {
            const w = (d.count / total) * 400;
            const rect = d.count > 0 ? <rect key={d.sentiment} x={x} y={4} width={w} height={36} rx={4} fill={COLOR[d.sentiment]} /> : null;
            x += w;
            return rect;
          })}
      </svg>
      <div className="legend">
        {data.map((d) => (
          <span key={d.sentiment}>
            <span className="swatch" style={{ background: COLOR[d.sentiment] }} aria-hidden="true" />
            {d.sentiment}: {d.count} ({pct(d.share)})
          </span>
        ))}
      </div>
      <details>
        <summary>View data table</summary>
        <div className="table-wrap">
          <table>
            <caption className="sr-only">Sentiment distribution</caption>
            <thead><tr><th scope="col">Sentiment</th><th scope="col" className="num">Reviews</th><th scope="col" className="num">Share</th></tr></thead>
            <tbody>
              {data.map((d) => (
                <tr key={d.sentiment}><th scope="row">{d.sentiment}</th><td className="num">{d.count}</td><td className="num">{pct(d.share)}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
