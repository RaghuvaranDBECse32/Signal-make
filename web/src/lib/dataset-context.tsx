'use client';

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { api } from './api';
import { EMPTY_FILTERS, type DatasetMeta, type Filters } from './types';

interface DatasetState {
  datasetId: string | null;
  meta: DatasetMeta | null;
  filters: Filters;
  ready: boolean;
  setDatasetId: (id: string | null) => void;
  setFilters: (f: Filters) => void;
  resetFilters: () => void;
}

const Ctx = createContext<DatasetState | null>(null);
const KEY = 'signal.dataset';
const ID_RE = /^[0-9a-f]{32}$/;

export function DatasetProvider({ children }: { children: ReactNode }) {
  const [datasetId, setId] = useState<string | null>(null);
  const [meta, setMeta] = useState<DatasetMeta | null>(null);
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const [ready, setReady] = useState(false);

  const setDatasetId = useCallback((id: string | null) => {
    setId(id);
    setFilters(EMPTY_FILTERS);
    try {
      if (id) window.localStorage.setItem(KEY, id);
      else window.localStorage.removeItem(KEY);
    } catch {
      /* storage unavailable (private mode): keep in memory only */
    }
  }, []);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(KEY);
      if (saved && ID_RE.test(saved)) setId(saved);
    } catch {
      /* ignore */
    }
    setReady(true);
  }, []);

  useEffect(() => {
    if (!datasetId) {
      setMeta(null);
      return;
    }
    const controller = new AbortController();
    api
      .dataset(datasetId)
      .then((m) => !controller.signal.aborted && setMeta(m))
      .catch((e) => {
        // An expired or unknown dataset resets the session instead of leaving a broken UI.
        if (!controller.signal.aborted && e?.status === 404) setDatasetId(null);
      });
    return () => controller.abort();
  }, [datasetId, setDatasetId]);

  const value = useMemo<DatasetState>(
    () => ({ datasetId, meta, filters, ready, setDatasetId, setFilters, resetFilters: () => setFilters(EMPTY_FILTERS) }),
    [datasetId, meta, filters, ready, setDatasetId],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useDataset(): DatasetState {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error('useDataset must be used inside <DatasetProvider>');
  return ctx;
}
