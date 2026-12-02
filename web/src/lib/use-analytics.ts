'use client';

import { api } from './api';
import type { Filters } from './types';
import { useRemote } from './use-remote';

export function useAnalytics(datasetId: string, filters: Filters) {
  return useRemote((signal) => api.analytics(datasetId, filters, signal), [datasetId, JSON.stringify(filters)]);
}
