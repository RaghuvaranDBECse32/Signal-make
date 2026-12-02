import { formatRating, pct } from '@/lib/format';
import type { Analytics } from '@/lib/types';

export function KpiCards({ data }: { data: Analytics }) {
  const share = Object.fromEntries(data.distribution.map((d) => [d.sentiment, d.share]));
  const items: [string, string][] = [
    ['Total reviews', data.total.toLocaleString()],
    ['Average rating', formatRating(data.average_rating)],
    ['Positive sentiment', pct(share.Positive ?? 0)],
    ['Neutral sentiment', pct(share.Neutral ?? 0)],
    ['Negative sentiment', pct(share.Negative ?? 0)],
  ];
  return (
    <section aria-label="Key figures" className="grid-kpi">
      {items.map(([label, value]) => (
        <div className="kpi" key={label}>
          <div className="label">{label}</div>
          <div className="value">{value}</div>
        </div>
      ))}
    </section>
  );
}
