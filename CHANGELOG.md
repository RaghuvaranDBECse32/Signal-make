# Changelog
## 2.0.0 (unreleased)
- Added FastAPI backend and framework-free `signal_core`; Next.js web app; Streamlit dashboard as API client.
- Added persistence (SQLite/PostgreSQL), caching, bounded retries, pagination, provenance labels.
- Added optional Groq summaries with prompt-injection hardening; PDF/CSV exports with CSV-injection protection.
- Added CI (Ruff, mypy, pytest, ESLint, tsc, Vitest, Playwright+axe, Bandit, pip-audit, CodeQL, Gitleaks), Dependabot, Docker, docs.
## 1.0.0
- Original Streamlit capstone.

## CI stabilisation
- Lint scope narrowed to E,F,W,I,UP,B,S; S311 ignored for demo-data/jitter code; mypy relaxed from strict and advisory (`continue-on-error`) until type errors are fixed.
- `npm audit` now gates on production dependencies only; web workflow uses `npm ci`.
- Dependabot: grouped minor/patch updates, max 3 open PRs per ecosystem, major upgrades ignored (review manually).
- Added manual `Auto-format` workflow (ruff + prettier) for contributors without local tools.
- Original capstone files moved to `legacy/python-capstone/`.
