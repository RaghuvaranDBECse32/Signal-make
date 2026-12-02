import { ORIGIN_LABEL } from '@/lib/format';
import type { Origin, Sentiment } from '@/lib/types';

const CLASS: Record<Sentiment, string> = { Positive: 'pos', Neutral: 'neu', Negative: 'neg' };
const MARK: Record<Sentiment, string> = { Positive: '▲', Neutral: '●', Negative: '▼' };

export function SentimentBadge({ sentiment }: { sentiment: Sentiment }) {
  return (
    <span className={`badge ${CLASS[sentiment]}`}>
      <span aria-hidden="true">{MARK[sentiment]}</span> {sentiment}
    </span>
  );
}

export function OriginBadge({ origin }: { origin: Origin }) {
  return <span className={`badge ${origin === 'synthetic' ? 'warn' : 'info'}`}>{ORIGIN_LABEL[origin]}</span>;
}
