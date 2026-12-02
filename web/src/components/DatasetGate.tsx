'use client';

import Link from 'next/link';
import type { ReactNode } from 'react';
import { useDataset } from '@/lib/dataset-context';
import { EmptyState, LoadingState } from './States';

/** Renders children only when a dataset exists; otherwise a clear next step. */
export function DatasetGate({ children }: { children: (datasetId: string) => ReactNode }) {
  const { datasetId, ready } = useDataset();
  if (!ready) return <LoadingState />;
  if (!datasetId)
    return (
      <div className="card">
        <EmptyState title="No feedback loaded yet">
          <p>Find an app, upload a survey CSV, or try the synthetic demo to see results here.</p>
          <p style={{ marginTop: 12 }}><Link className="btn primary" href="/">Go to Overview</Link></p>
        </EmptyState>
      </div>
    );
  return <>{children(datasetId)}</>;
}
