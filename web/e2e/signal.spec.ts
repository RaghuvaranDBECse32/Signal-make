import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

// Runs against the real FastAPI backend in synthetic-demo mode (no network or API keys).
const PAGES = ['/', '/reviews', '/insights', '/reports', '/advanced'];

test('demo flow: load synthetic data, labelled as synthetic', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: /demo/i }).first().click();
  await expect(page.getByText(/synthetic/i).first()).toBeVisible();
});

for (const path of PAGES) {
  test(`no serious accessibility violations on ${path}`, async ({ page }) => {
    await page.goto(path);
    await page.waitForLoadState('networkidle');
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag22aa']).analyze();
    const serious = results.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
    expect(serious, JSON.stringify(serious.map((v) => v.id))).toEqual([]);
  });
}

test('favicon and logo are served', async ({ request }) => {
  expect((await request.get('/favicon.ico')).ok()).toBeTruthy();
  expect((await request.get('/logo.svg')).ok()).toBeTruthy();
});

for (const width of [375, 768, 1280]) {
  test(`Overview responsive layout and axe check at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto('/');
    await page.getByRole('button', { name: /demo/i }).first().click();
    await expect(page.getByText(/Synthetic demo data/i).first()).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Sentiment trend' })).toBeVisible();
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag22aa']).analyze();
    const serious = results.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
    expect(serious, JSON.stringify(serious.map((v) => v.id))).toEqual([]);
    await page.screenshot({ path: `test-results/overview-${width}.png`, fullPage: true });
  });
}
