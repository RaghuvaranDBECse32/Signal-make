'use client';

import type { ReactNode } from 'react';
import { DatasetProvider } from '@/lib/dataset-context';

export function Providers({ children }: { children: ReactNode }) {
  return <DatasetProvider>{children}</DatasetProvider>;
}
