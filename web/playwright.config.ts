import { defineConfig, devices } from '@playwright/test';

// The e2e suite runs against the real FastAPI backend (demo mode needs no network or keys).
export default defineConfig({
  testDir: './e2e',
  timeout: 45_000,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['github'], ['html', { open: 'never' }]] : 'list',
  use: { baseURL: 'http://localhost:3000', trace: 'retain-on-failure' },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
    { name: 'mobile', use: { ...devices['Pixel 7'] } },
  ],
  webServer: [
    {
      command: 'python -m uvicorn api.asgi:app --port 8000',
      cwd: '../backend',
      url: 'http://localhost:8000/healthz',
      reuseExistingServer: !process.env.CI,
      env: { SIGNAL_ENV: 'test', SIGNAL_DATABASE_URL: 'sqlite:///./data/e2e.db', SIGNAL_RATE_LIMIT_PER_MINUTE: '5000' },
    },
    {
      command: process.env.CI ? 'npm run start' : 'npm run dev',
      url: 'http://localhost:3000',
      reuseExistingServer: !process.env.CI,
      env: { BACKEND_URL: 'http://localhost:8000' },
    },
  ],
});
