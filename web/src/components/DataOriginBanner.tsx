import { ORIGIN_LABEL } from '@/lib/format';
import type { Analytics, Origin } from '@/lib/types';

export function DataOriginBanner({ provenance }: { provenance: Analytics['provenance'] }) {
  const parts = Object.entries(provenance.by_origin).map(
    ([origin, n]) => `${ORIGIN_LABEL[origin as Origin] ?? origin}: ${n}`,
  );
  return (
    <div className={`banner ${provenance.includes_synthetic ? 'warn' : ''}`} role="note">
      {provenance.includes_synthetic && (
        <strong>Synthetic demo data. This does not describe a real application. </strong>
      )}
      <span>Data origin — {parts.join(' · ') || 'no data'}</span>
    </div>
  );
}
