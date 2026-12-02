'use client';

import { DataOriginBanner } from '@/components/DataOriginBanner';
import { DatasetGate } from '@/components/DatasetGate';
import { FeatureRequests } from '@/components/FeatureRequests';
import { FilterPanel } from '@/components/FilterPanel';
import { IssuesTable } from '@/components/IssuesTable';
import { ErrorState, LoadingState } from '@/components/States';
import { useDataset } from '@/lib/dataset-context';
import { describeDirection } from '@/lib/format';
import { useAnalytics } from '@/lib/use-analytics';

function Insights({ datasetId }: { datasetId: string }) {
  const { filters } = useDataset();
  const state = useAnalytics(datasetId, filters);
  if (state.status === 'loading') return <LoadingState />;
  if (state.status === 'error') return <ErrorState message={state.message} />;
  const d = state.data;
  return (
    <>
      <DataOriginBanner provenance={d.provenance} />
      <section className="card stack" aria-labelledby="iss-h">
        <h2 id="iss-h">Issue priorities</h2>
        <p className="muted">
          Priority = severity weight × summed negative sentiment intensity, so it rises with how often, how seriously and how
          negatively an issue is mentioned. Themes are keyword-based: a triage aid, not a diagnosis.
        </p>
        <IssuesTable issues={d.issues} />
      </section>
      <FeatureRequests data={d.feature_requests} />
      <section className="card stack" aria-labelledby="tr-h">
        <h2 id="tr-h">Sentiment direction</h2>
        <p>Week over week: <strong>{describeDirection(d.trend_summary.direction, d.trend_summary.delta)}</strong></p>
        <p className="muted small">{d.sentiment_note}</p>
      </section>
    </>
  );
}

export default function InsightsPage() {
  return (
    <>
      <h1>Insights</h1>
      <DatasetGate>
        {(id) => (
          <>
            <FilterPanel />
            <Insights datasetId={id} />
          </>
        )}
      </DatasetGate>
    </>
  );
}
