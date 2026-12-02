# Capstone requirement traceability

| Capstone requirement | Source location | Notes |
|---|---|---|
| Google Play reviews | `backend/signal_core/providers/google_play.py` | Unofficial scraper; provider may be blocked |
| Apple App Store reviews | `backend/signal_core/providers/apple.py` | Public endpoint; limited review window |
| CSV feedback upload | `backend/signal_core/csv_import.py`, `backend/api/routes/datasets.py` | Bounded validation and normalized rows |
| Sentiment analysis | `backend/signal_core/sentiment.py` | VADER, polarity score and derived strength |
| Trends | `backend/signal_core/analysis.py` | Date buckets and direction summary |
| Recurring issues/topics | `backend/signal_core/analysis_topics.py` | Rules/keywords, not a trained topic model |
| Issue priority | `backend/signal_core/analysis.py` | Severity weighted by frequency and negative intensity |
| Streamlit dashboard and filters | `dashboard/app.py` | Python analytics client over shared API |
| Next.js UI | `web/src/app/`, `web/src/components/` | Additional responsive primary web interface |
| SQLite persistence | `backend/signal_core/storage.py` | Configured via `SIGNAL_DATABASE_URL` |
| PDF weekly report | `backend/signal_core/reports.py` | ReportLab output |
| CSV export | `backend/signal_core/reports.py` | Formula neutralization |
| Optional AI summary | `backend/signal_core/summarizer.py` | Groq key optional; rule-based fallback |
| Tests | `backend/tests/`, `dashboard/tests/`, `web/src/**/*.test.tsx` | Actual run results belong in `VALIDATION_STATUS.md` |
| CI/CD | `.github/workflows/` | GitHub Actions definitions |
| Security/configuration | `backend/api/middleware.py`, `backend/signal_core/config.py`, `.env.example` | Safeguards and known risks documented |
| Free single-platform demo | `Dockerfile`, `deploy/`, `render.yaml` | Must be deployed and verified in Render account |
