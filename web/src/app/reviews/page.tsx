'use client';

import { DatasetGate } from '@/components/DatasetGate';
import { FilterPanel } from '@/components/FilterPanel';
import { ReviewsTable } from '@/components/ReviewsTable';
import { useEffect, useState } from 'react';
import { useDataset } from '@/lib/dataset-context';

export default function ReviewsPage() {
  const { filters } = useDataset();
  const [topic, setTopic] = useState('');
  useEffect(() => { setTopic(new URLSearchParams(window.location.search).get('topic') ?? ''); }, []);
  return (
    <>
      <h1>Reviews</h1>
      <DatasetGate>
        {(id) => (
          <>
            <FilterPanel open />
            <ReviewsTable datasetId={id} filters={filters} topic={topic} />
          </>
        )}
      </DatasetGate>
    </>
  );
}
