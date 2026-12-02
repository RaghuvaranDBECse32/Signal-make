# Testing strategy

## Backend

Run from the repository root:

```bash
cd backend
pip install -r requirements-dev.txt
pytest --cov --cov-report=term-missing
ruff check .
ruff format --check .
mypy
```

The configured `fail_under=85` target applies to measured backend coverage; it is not a claimed result until pytest-cov prints the actual percentage.

## Streamlit

```bash
cd dashboard
pip install -r requirements.txt
pytest -q tests
```

The dashboard tests use Streamlit AppTest and mocked API access.

## Frontend

```bash
cd web
npm ci
npm run lint
npm run typecheck
npm run format:check
npm run test:coverage
npm run build
```

## End-to-end accessibility

```bash
cd web
npx playwright install chromium
npm run e2e
```

The Playwright spec includes axe checks. Run the browser tests against the app/API stack; a skipped browser run is not a pass.

## Live provider tests

```bash
cd backend
pytest -m live -q
```

These tests require internet access and can be affected by app-store provider changes. Keep them separate from deterministic mocked CI checks.
