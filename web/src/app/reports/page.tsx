'use client';

import { useState } from 'react';
import { AiSummary } from '@/components/AiSummary';
import { DatasetGate } from '@/components/DatasetGate';
import { FilterPanel } from '@/components/FilterPanel';
import { LoadingState } from '@/components/States';
import { api } from '@/lib/api';
import { useDataset } from '@/lib/dataset-context';
import type { Summary } from '@/lib/types';

function Reports({ datasetId }: { datasetId: string }) {
  const { filters } = useDataset();
  const [summary, setSummary] = useState<Summary | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function generate() {
    setBusy(true); setError(null);
    try { setSummary(await api.summary(datasetId, filters)); }
    catch (e) { setError(e instanceof Error ? e.message : 'Could not generate the summary.'); }
    finally { setBusy(false); }
  }

  return (
    <>
      <section className="card stack" aria-labelledby="dl-h">
        <h2 id="dl-h">Download</h2>
        <p className="muted">Exports use the filters currently applied. The PDF covers the seven days ending at the latest filtered review.</p>
        <div className="row">
          <a className="btn primary" href={api.exportUrl(datasetId, 'report.pdf', filters)} download>Download weekly PDF report</a>
          <a className="btn" href={api.exportUrl(datasetId, 'export.csv', filters)} download>Download analysed CSV</a>
        </div>
      </section>
      <section className="card stack" aria-labelledby="gen-h">
        <h2 id="gen-h">Executive summary</h2>
        <p className="muted">Uses Groq when the server has an API key; otherwise a rule-based summary. AI text is clearly labelled and is never presented as verified fact.</p>
        <div><button type="button" className="btn" onClick={generate} disabled={busy}>Generate summary</button></div>
        {busy && <LoadingState label="Generating summary…" />}
        {error && <div className="banner error" role="alert">{error}</div>}
      </section>
      {summary && <AiSummary summary={summary} />}
    </>
  );
}

export default function ReportsPage() {
  return (
    <>
      <h1>Reports</h1>
      <DatasetGate>
        {(id) => (
          <>
            <FilterPanel />
            <Reports datasetId={id} />
          </>
        )}
      </DatasetGate>
    </>
  );
}
