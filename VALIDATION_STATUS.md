# Signal 2.0 validation status

Last local verification: **1 December 2026**. This ledger separates checks run on the source package from checks that require dependency downloads, Docker or the owner's hosting accounts.

| Check | Result | Evidence / limitation |
|---|---|---|
| ZIP extraction and source merge | Passed | Merged from the uploaded `signal-github-upload.zip`; original files retained under `backend/`, `web/`, `dashboard/` and `legacy/`. |
| Required repository layout | Passed | 26 required files present in `python scripts/verify.py`. |
| Secret-file and package-shadow checks | Passed | No `.env` or secrets files included in the source archive; no top-level `signal` package shadowing Python stdlib. |
| Backend unit/API tests | **151 passed, 0 failed, 2 deselected** | `cd backend && pytest -q --cov --cov-report=term-missing`; Python 3.13.5 in this environment. |
| Backend coverage | **94.90%** | Measured by pytest-cov; configured fail-under target is 85%. |
| Python syntax compilation | Passed | `python -m compileall -q backend dashboard scripts deploy`. |
| FastAPI reverse-proxy root path | Passed | Live Uvicorn process returned `/readyz` healthy and `/openapi.json` advertised exactly `[{"url":"/backend"}]`; app shutdown closed the in-memory SQLite connection. |
| Render Blueprint | Passed | Parsed `render.yaml`; verified one Docker web service, `plan: free`, root Dockerfile and `/backend/readyz` health check. |
| Next.js config syntax | Passed | `node --check web/next.config.mjs`. |
| Nginx configuration | Passed | `nginx -t` on rendered configs for ports 10000 and 12345. |
| Git history and tracked-secret scan | Skipped | Uploaded ZIP has no `.git` metadata. Update the existing HiDevs-linked clone/branch to preserve its actual history. |
| Ruff / mypy / Bandit | Skipped | Tools are not installed in this runtime; CI workflows are included for GitHub Actions. |
| Streamlit AppTest | Skipped | Streamlit is not installed in this runtime; dashboard tests are included. |
| Next.js lint, typecheck, Vitest and production build | Skipped | `web/node_modules` is absent and npm registry network access is unavailable here. |
| Live Google Play / Apple review calls | Skipped | Requires live network access and can change with provider limits. |
| Docker image build / multi-process startup | Not verified | Docker CLI is unavailable in this runtime. |
| Render public deployment / memory behavior | Pending owner action | Must be deployed and tested in the user's Render account. |
| HiDevs video recording / portal resubmission | Pending owner action | Requires the running app, recording and portal submission. |

## Verification script output

`python scripts/verify.py` reported **8 passed, 0 failed, 9 skipped**. The backend pytest step within that script reported **151 passed, 2 deselected** and measured **94.90%** coverage. Skipped checks are not passes. The final pytest run completed without warning output after the test fixtures switched to file-backed temporary SQLite and the API lifecycle gained deterministic connection cleanup.

## What must not be claimed yet

Do not claim the Docker image built successfully, the Render URL is live, Google Play/Apple live integrations were tested, the Streamlit runtime or Next.js production build passed, or that the HiDevs portal accepted the resubmission. Record those only after the relevant real run.
