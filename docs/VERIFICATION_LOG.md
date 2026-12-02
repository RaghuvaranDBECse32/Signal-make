# Verification log

Generated 2026-12-01 16:55 by `scripts/verify.py` on this machine.

| Check | Status | Detail |
|---|---|---|
| Repository layout | PASSED | 27 required files present |
| No stdlib-shadowing 'signal' package | PASSED |  |
| No local secret files included | PASSED | no .env or secrets files in the source archive |
| Git tracked secret scan | SKIPPED | source archive has no .git metadata |
| Git history | SKIPPED | not a git checkout |
| Render Free manifest | PASSED | one Docker web service, free plan and /backend/readyz health check |
| Next.js config syntax | PASSED |  |
| Nginx config syntax (port 10000) | PASSED | nginx: configuration file /tmp/signal-nginx-10000.conf test is successful |
| Nginx config syntax (port 12345) | PASSED | nginx: configuration file /tmp/signal-nginx-12345.conf test is successful |
| Backend tests (mocked) + coverage | PASSED | signal_core/synthetic.py                  29      0     10      0   100% | Required test coverage of 85.0% reached. Total coverage: 94.90% | 151 passed, 2 deselected in 3.14s |
| Backend ruff check . | SKIPPED | ruff not installed |
| Backend ruff format --check . | SKIPPED | ruff not installed |
| Backend mypy | SKIPPED | mypy not installed |
| Backend bandit | SKIPPED | bandit not installed |
| Dashboard AppTest | SKIPPED | streamlit/pytest not installed: pip install -r dashboard/requirements.txt |
| Web checks | SKIPPED | run `cd web && npm install` first |
| Live store tests | SKIPPED | pass --live (needs internet) |

SKIPPED means the check did not run - it is not a pass. GitHub Actions and deployment URLs are not covered here.
