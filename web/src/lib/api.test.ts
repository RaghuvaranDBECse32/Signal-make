import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';
import { afterAll, afterEach, beforeAll, describe, expect, it } from 'vitest';
import { ApiError, api, apiUrl, filterQuery } from './api';
import { EMPTY_FILTERS } from './types';
import { describeDirection, formatRating, pct } from './format';

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

describe('filterQuery', () => {
  it('is empty for default filters', () => {
    expect(filterQuery(EMPTY_FILTERS)).toBe('');
  });
  it('serialises every active filter', () => {
    const q = new URLSearchParams(
      filterQuery({
        ...EMPTY_FILTERS,
        sources: ['Google Play', 'CSV'],
        sentiments: ['Negative'],
        dateFrom: '2026-01-01',
        ratingMin: 2,
        q: ' login ',
      }),
    );
    expect(q.getAll('sources')).toEqual(['Google Play', 'CSV']);
    expect(q.get('sentiments')).toBe('Negative');
    expect(q.get('date_from')).toBe('2026-01-01');
    expect(q.get('rating_min')).toBe('2');
    expect(q.get('q')).toBe('login');
  });
});

describe('api client', () => {
  it('routes through the same-origin /backend proxy', () => {
    expect(apiUrl('/healthz')).toMatch(/\/backend\/healthz$/);
  });

  it('surfaces structured API errors', async () => {
    server.use(
      http.get(/\/backend\/api\/v1\/apps\/search/, () =>
        HttpResponse.json({ error: { code: 'x', message: 'Both catalogs are down' } }, { status: 502 }),
      ),
    );
    await expect(api.search('spotify', 'us')).rejects.toMatchObject({
      status: 502,
      message: 'Both catalogs are down',
    });
  });

  it('reports network failures without leaking internals', async () => {
    server.use(http.get(/\/backend\/api\/v1\/apps\/search/, () => HttpResponse.error()));
    const err = await api.search('spotify', 'us').catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(0);
    expect(err.message).toMatch(/Cannot reach/);
  });
});

describe('format helpers', () => {
  it('formats values', () => {
    expect(pct(0.256)).toBe('26%');
    expect(formatRating(null)).toBe('Not provided');
    expect(formatRating(4.5)).toBe('4.50 / 5');
    expect(describeDirection('insufficient_data', null)).toBe('insufficient data');
    expect(describeDirection('declining', -0.12)).toBe('declining (-0.12)');
  });
});
