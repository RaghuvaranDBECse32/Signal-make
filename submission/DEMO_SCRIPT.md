# Signal 2.0 — 3 to 4 minute demo script

Record the real running app. Do not record a static mockup as if it were interactive. Use synthetic data unless you have confirmed permission to use the real review content.

1. **Opening (15 sec):** State the problem: app feedback is scattered across Google Play, Apple App Store and CSV surveys. Introduce Signal 2.0.
2. **Architecture (25 sec):** Show the main workflow: three sources → feedback aggregation/analysis engine → shared FastAPI → SQLite → Next.js + Streamlit + PDF reports. Explain that both interfaces call the same backend.
3. **Collection (35 sec):** Open the app, choose the clearly labelled synthetic demo or upload a small CSV. Show the data-origin notice. For a live source, show the provider and its returned status; do not imply a source succeeded when it did not.
4. **Streamlit (40 sec):** Open `/dashboard/`. Show the source panel, date/source/sentiment/rating/text filters, sentiment trend, recurring-issue chart and priority ranking.
5. **Analysis (45 sec):** Open the Next.js UI. Show sentiment KPI cards, trend graph, review explorer and issue/priority sections. Mention VADER polarity and explain that its strength is not a calibrated probability.
6. **Reports (25 sec):** Generate a PDF and CSV, open them briefly, and show the report disclosure for synthetic data if demo data was used.
7. **API and engineering (30 sec):** Open `/backend/docs` and `/backend/readyz`. Briefly show `backend/signal_core`, automated tests and CI workflows in GitHub.
8. **Close (15 sec):** Summarize the shared engine, provenance, optional AI summary and known free-hosting limitation: SQLite on Render Free is not durable across spin-down/restarts.

**Before recording:** make sure the API, UI and dashboard load; use a readable browser zoom; hide account secrets; show one successful import, chart and report. Keep the original recording file for the HiDevs portal.
