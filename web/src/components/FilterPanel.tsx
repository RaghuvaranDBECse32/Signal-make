'use client';

import { useDataset } from '@/lib/dataset-context';
import { FilterBar } from './FilterBar';

/** Filters are shared across pages so Overview, Reviews, Insights and Reports always agree. */
export function FilterPanel({ open = false }: { open?: boolean }) {
  const { filters, setFilters } = useDataset();
  return (
    <details open={open} className="stack">
      <summary>Filters</summary>
      <FilterBar filters={filters} onChange={setFilters} />
    </details>
  );
}
