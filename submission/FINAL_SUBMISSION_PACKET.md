# Signal 2.0 — HiDevs submission pack

**Deadline workflow:** use this checklist in order. Keep the submission factual; do not mark a cloud build, live provider or portal submission complete until you have seen it succeed.

## 1. Put the source in the correct GitHub repository

The earlier HiDevs evaluation was attached to `feedback-intelligence-system`. Open the HiDevs project page and confirm which repository is linked to the capstone. Update that same repository unless the portal explicitly allows changing it. Do not submit the old Next.js-only snapshot by itself; this package includes the Python Streamlit implementation required by the original brief and a Next.js frontend as an additional interface.

Extract the ZIP and copy its contents into the existing local Git clone. Preserve the existing `.git` folder. Then use:

```powershell
git status
git checkout -b signal-2.0-resubmission
git add -A
git diff --cached --stat
git commit -m "feat: consolidate Signal 2.0 feedback intelligence platform"
git push -u origin signal-2.0-resubmission
```

Do not add `.env`, API keys, databases, private review exports or `node_modules`. Merge the branch into the branch HiDevs expects if required, then save the final commit SHA.

## 2. Attempt the free Render deployment

Use the root `render.yaml` as a Blueprint. Confirm it is exactly one **Docker Web Service / Free** and that no paid resources or persistent disk are selected. Allow the Docker build to finish. Open the public root URL and test `/dashboard/`, `/backend/docs`, `/backend/healthz` and `/backend/readyz`.

The free deployment is a demonstration environment. Render Free sleeps after idle time and its filesystem is ephemeral; SQLite data can disappear when the service spins down, restarts or redeploys. Do not upload confidential feedback. If the service is slow to start, wait for the free instance to wake and retry. If the deployment fails, capture the relevant build/runtime log rather than claiming it is live.

## 3. Record a real demonstration

Follow `DEMO_SCRIPT.md` and record the running application (3–4 minutes). Minimum sequence:

1. Show Signal 2.0 title and the multi-source flow.
2. Load the clearly labelled synthetic demo or upload a small CSV.
3. Show the sentiment distribution and trend.
4. Show recurring issue categories and priority ranking.
5. Open the Streamlit dashboard and demonstrate source/date/sentiment/rating/text filters.
6. Generate and open the PDF and CSV reports.
7. Show `/backend/docs` and the repository's tests/CI configuration.

Use synthetic demo data unless you have permission to share live review content. Keep the recording unedited enough that the evaluator can see the product is interactive.

## 4. Paste this project description into the portal

> **Signal 2.0 — Unified Hybrid Feedback Intelligence Platform** is a multi-source feedback analysis system for public app-store reviews and survey CSV data. Google Play and Apple App Store integrations collect available public reviews; CSV import supports structured feedback. A shared FastAPI backend validates and normalizes inputs, records source provenance, stores datasets in SQLite, and exposes one analysis contract to both the Next.js web interface and the Python Streamlit analytics dashboard. The system provides Positive/Neutral/Negative VADER sentiment labels, sentiment trends, rule-based topic and recurring-issue analysis, severity-based priority ranking, interactive filters, optional AI-assisted summaries with a rule-based fallback, and downloadable weekly PDF/CSV reports. Synthetic demo data is explicitly labelled. The project includes modular backend services, request validation, upload limits, error handling, environment configuration, security middleware, automated backend tests, frontend/dashboard test sources, GitHub Actions workflows, Docker packaging and deployment documentation. The attached repository, verification log and recorded demonstration show the implementation and clearly distinguish completed local checks from pending live deployment checks.

## 5. Attach evidence

- GitHub repository URL and final commit SHA.
- Render URL only after deployment succeeds; otherwise say deployment is pending.
- Demo recording/video link or portal upload.
- `README.md`, `submission/PROJECT_SUMMARY.md`, this document and `VALIDATION_STATUS.md`.
- `docs/VERIFICATION_LOG.md` and actual GitHub Actions run links after CI completes.

## What can be claimed from this package now

The current local verification record reports **151 backend tests passed, 2 deselected and 94.90% measured backend coverage**. Python compilation, Render manifest parsing, Next.js config syntax and Nginx syntax at ports 10000 and 12345 passed. Streamlit AppTest, Next.js dependency-backed tests/build, Docker image build, live store calls, Render deployment and HiDevs portal resubmission still require execution in the user's environment. See `VALIDATION_STATUS.md` for the full ledger.
