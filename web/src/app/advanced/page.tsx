'use client';

import { useDataset } from '@/lib/dataset-context';

const DASHBOARD = process.env.NEXT_PUBLIC_DASHBOARD_URL || 'http://localhost:8501';

export default function AdvancedPage() {
  const { datasetId } = useDataset();
  const href = datasetId ? `${DASHBOARD}?dataset=${datasetId}` : DASHBOARD;
  return (
    <>
      <h1>Advanced Analytics</h1>
      <section className="card stack">
        <p>
          The Streamlit dashboard is a second interface on the same backend and the same numbers. Use it for deeper
          exploration, interactive charts and exports.
        </p>
        <p className="muted">
          {datasetId ? 'Your current dataset opens automatically.' : 'No dataset is loaded; you can load one inside the dashboard.'}
        </p>
        <div><a className="btn primary" href={href} target="_blank" rel="noopener noreferrer">Open the analytics dashboard (new tab)</a></div>
      </section>
    </>
  );
}
