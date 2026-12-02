import type { Analytics } from '@/lib/types';

export function FeatureRequests({ data }: { data: Analytics['feature_requests'] }) {
  return (
    <section className="card stack" aria-labelledby="fr-h">
      <h2 id="fr-h">Feature requests</h2>
      <p className="muted">{data.count} review{data.count === 1 ? '' : 's'} mention a feature request. Detection is phrase-based and may miss or over-match.</p>
      {data.examples.length > 0 && (
        <ul className="stack" style={{ paddingLeft: 20, margin: 0 }}>
          {data.examples.map((e, i) => (
            <li key={`${e.date}-${i}`}>
              {e.text} <span className="muted small">— {e.source}, {e.date}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
