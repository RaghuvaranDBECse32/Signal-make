import type { Origin } from './types';

export const pct = (v: number) => `${Math.round(v * 100)}%`;
export const ORIGIN_LABEL: Record<Origin, string> = {
  live: 'Live',
  cached: 'Cached',
  synthetic: 'Synthetic demo',
  upload: 'CSV upload',
};
export const COUNTRIES: Record<string, string> = {
  us: 'United States',
  in: 'India',
  gb: 'United Kingdom',
  ca: 'Canada',
  au: 'Australia',
  de: 'Germany',
  fr: 'France',
  jp: 'Japan',
  br: 'Brazil',
  sg: 'Singapore',
};
export function formatRating(v: number | null): string {
  return v === null ? 'Not provided' : `${v.toFixed(2)} / 5`;
}
export function describeDirection(d: string, delta: number | null): string {
  const label = d.replace('_', ' ');
  return delta === null ? label : `${label} (${delta > 0 ? '+' : ''}${delta.toFixed(2)})`;
}
