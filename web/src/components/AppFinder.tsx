'use client';

import { useState, type FormEvent } from 'react';
import { ApiError, api } from '@/lib/api';
import { useDataset } from '@/lib/dataset-context';
import { COUNTRIES } from '@/lib/format';
import type { AppInfo, SourceStatus } from '@/lib/types';
import { LoadingState } from './States';

export function AppFinder({ onSources, onValidation }: { onSources?: (sources: SourceStatus[]) => void; onValidation?: (result: import('@/lib/types').UploadResponse) => void }) {
  const { datasetId, setDatasetId } = useDataset();
  const [query, setQuery] = useState('');
  const [country, setCountry] = useState('us');
  const [results, setResults] = useState<AppInfo[]>([]);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [searched, setSearched] = useState(false);
  const [selected, setSelected] = useState<Record<string, AppInfo>>({});
  const [limit, setLimit] = useState(100);
  const [manualGoogle, setManualGoogle] = useState('');
  const [manualApple, setManualApple] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState<'search' | 'collect' | 'csv' | 'demo' | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [statuses, setStatuses] = useState<SourceStatus[]>([]);

  const google = selected['Google Play']?.app_id || manualGoogle.trim();
  const apple = selected['Apple App Store']?.app_id || manualApple.trim();

  const fail = (e: unknown) => {
    setError(e instanceof Error ? e.message : 'Something went wrong.');
    if (e instanceof ApiError && e.sources) { setStatuses(e.sources); onSources?.(e.sources); }
  };

  async function search(e: FormEvent) {
    e.preventDefault();
    setError(null); setNotice(null);
    if (query.trim().length < 2) return setError('Enter at least two characters, or paste a store URL.');
    setBusy('search');
    try {
      const res = await api.search(query.trim(), country);
      setResults(res.results); setWarnings(res.warnings); setSearched(true);
    } catch (err) { fail(err); } finally { setBusy(null); }
  }

  async function collect() {
    setError(null); setNotice(null); setStatuses([]);
    setBusy('collect');
    const primary = selected['Google Play'] ?? selected['Apple App Store'];
    try {
      const res = await api.collect({
        google_app_id: google || null, apple_app_id: apple || null, country, limit,
        dataset_id: datasetId, app: primary ?? { name: manualGoogle || manualApple || 'Manually identified app' },
      });
      setStatuses(res.sources);
      onSources?.(res.sources);
      if (res.dataset_id) setDatasetId(res.dataset_id);
      setNotice(`Collected ${res.added} new review${res.added === 1 ? '' : 's'}. ${res.total} in total.`);
    } catch (err) { fail(err); } finally { setBusy(null); }
  }

  async function importCsv() {
    if (!file) return;
    setError(null); setNotice(null); setBusy('csv');
    try {
      const res = await api.upload(file, datasetId);
      onValidation?.(res);
      setDatasetId(res.dataset_id);
      setNotice(`Imported ${res.added} review${res.added === 1 ? '' : 's'} from ${file.name}. Skipped ${res.dropped_empty_text + res.dropped_bad_date + res.dropped_duplicates} invalid or duplicate rows.`);
    } catch (err) { fail(err); } finally { setBusy(null); }
  }

  async function demo() {
    setError(null); setNotice(null); setBusy('demo');
    try {
      const meta = await api.demo();
      setDatasetId(meta.id);
    } catch (err) { fail(err); } finally { setBusy(null); }
  }

  return (
    <div className="stack">
      <section className="card stack" aria-labelledby="find-h">
        <h2 id="find-h">1. Find your app</h2>
        <form className="row" onSubmit={search} role="search" aria-label="Search applications">
          <label style={{ flex: 1, minWidth: 220 }}>App name, store URL or ID
            <input type="text" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Spotify, a Play Store link, or an App Store link" maxLength={200} autoComplete="off" />
          </label>
          <label>Country
            <select value={country} onChange={(e) => setCountry(e.target.value)}>
              {Object.entries(COUNTRIES).map(([code, name]) => <option key={code} value={code}>{name}</option>)}
            </select>
          </label>
          <button type="submit" className="btn primary" disabled={busy !== null}>Search apps</button>
        </form>
        {busy === 'search' && <LoadingState label="Searching Google Play and the App Store…" />}
        {warnings.map((w) => <div key={w} className="banner warn" role="status">{w}</div>)}
        {searched && busy !== 'search' && results.length === 0 && (
          <div className="banner" role="status">No apps found. Check the spelling, paste a store URL, or use Advanced settings.</div>
        )}
        {results.length > 0 && (
          <ul className="results" aria-label="Search results. Select the exact app.">
            {results.map((r) => {
              const isSel = selected[r.store]?.app_id === r.app_id;
              return (
                <li className="result" key={`${r.store}-${r.app_id}`}>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  {r.icon ? <img className="icon" src={r.icon} alt="" width={52} height={52} loading="lazy" referrerPolicy="no-referrer" /> : <span className="icon" aria-hidden="true" />}
                  <div className="info">
                    <strong>{r.name || 'Unnamed app'}</strong>
                    <div className="muted small">{r.developer || 'Developer unavailable'} · {r.store}{typeof r.rating === 'number' ? ` · ${r.rating.toFixed(1)}/5 store rating` : ''}</div>
                  </div>
                  <button type="button" className="btn" aria-pressed={isSel} aria-label={`${isSel ? 'Selected' : 'Select'} ${r.name} on ${r.store}`} onClick={() => setSelected((s) => (isSel ? Object.fromEntries(Object.entries(s).filter(([k]) => k !== r.store)) : { ...s, [r.store]: r }))}>
                    {isSel ? 'Selected ✓' : 'Select'}
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </section>

      <section className="card stack" aria-labelledby="coll-h">
        <h2 id="coll-h">2. Collect reviews</h2>
        <p className="muted">
          {google || apple ? `Ready: ${[google && 'Google Play', apple && 'Apple App Store'].filter(Boolean).join(' + ')}.` : 'Select an app above or enter an ID under Advanced settings.'}
        </p>
        <div className="row">
          <label>Reviews per store
            <select value={limit} onChange={(e) => setLimit(Number(e.target.value))}>
              {[50, 100, 200, 500].map((n) => <option key={n} value={n}>{n}</option>)}
            </select>
          </label>
          <button type="button" className="btn primary" onClick={collect} disabled={busy !== null || !(google || apple)}>Collect and analyse</button>
        </div>
        <p className="muted small">Stores may return fewer reviews than requested. Apple exposes at most about 500 recent reviews.</p>
        <details>
          <summary>Advanced settings: enter store IDs manually</summary>
          <div className="row" style={{ marginTop: 12 }}>
            <label>Google Play package ID
              <input type="text" value={manualGoogle} onChange={(e) => setManualGoogle(e.target.value)} placeholder="com.spotify.music" maxLength={150} />
            </label>
            <label>Apple App Store numeric ID
              <input type="text" inputMode="numeric" value={manualApple} onChange={(e) => setManualApple(e.target.value)} placeholder="324684580" maxLength={15} />
            </label>
          </div>
        </details>
        {busy === 'collect' && <LoadingState label="Collecting reviews. This can take up to a minute…" />}
        {statuses.length > 0 && (
          <ul className="stack" style={{ listStyle: 'none', padding: 0, margin: 0 }} aria-label="Source results">
            {statuses.map((s) => (
              <li key={s.source} className={`banner ${s.status === 'ok' ? 'success' : 'warn'}`} role="status">
                <strong>{s.source}:</strong> {s.status === 'ok' ? `${s.count} reviews (${s.origin})` : s.status === 'empty' ? 'no usable reviews returned' : 'failed'}
                {s.message ? ` — ${s.message}` : ''}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="card stack" aria-labelledby="other-h">
        <h2 id="other-h">Or use other feedback</h2>
        <div className="row">
          <label>Survey CSV (text, date, optional rating)
            <input type="file" accept=".csv,text/csv" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </label>
          <button type="button" className="btn" onClick={importCsv} disabled={!file || busy !== null}>Import CSV</button>
        </div>
        <div className="row" style={{ alignItems: 'center' }}>
          <button type="button" className="btn" onClick={demo} disabled={busy !== null}>Use synthetic demo data</button>
          <span className="muted small">Generated sample data, always labelled synthetic. Never real store results.</span>
        </div>
      </section>

      {error && <div className="banner error" role="alert">{error}</div>}
      {notice && <div className="banner success" role="status">{notice}</div>}
    </div>
  );
}
