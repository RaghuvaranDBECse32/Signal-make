# HiDevs Capstone — Signal 2.0

## Project title
**Signal 2.0: Unified Hybrid Feedback Intelligence Platform**

## Problem statement
App reviews and survey comments are distributed across store pages and uploaded files. Product teams need one repeatable workflow to combine that feedback, identify sentiment patterns, find recurring complaints and understand which issues deserve attention first.

## Solution
Signal 2.0 is a multi-source feedback analytics system. It collects public Google Play and Apple App Store reviews where provider endpoints are available, accepts survey CSV files, validates and normalizes the records, stores a dataset in SQLite, and exposes shared analysis through FastAPI. The Streamlit dashboard provides the Python analytics workflow requested for the capstone. A Next.js interface is included as an additional user-facing experience; it consumes the same API and does not duplicate domain logic.

## Core workflow
1. Discover or select an app, or import a survey CSV.
2. Collect/normalize review text, timestamps, ratings and source labels.
3. Deduplicate and retain provenance for live, cached, upload and synthetic data.
4. Run VADER sentiment classification and rule-based issue/topic analysis.
5. Review sentiment distribution, date trends, issue frequency and priority ranking.
6. Filter by date, source, sentiment, rating and review text.
7. Export a weekly PDF report or analyzed CSV; optionally generate an AI-assisted summary when a Groq key is configured.

## Technology
Python 3.11, FastAPI, Pandas, VADER Sentiment, SQLite, ReportLab, Streamlit, Plotly, Next.js, React, TypeScript, Nginx, Docker, GitHub Actions and pytest/Vitest/Playwright test tooling.

## Design and engineering decisions
- FastAPI is the single service boundary and shared business-logic layer.
- Streamlit remains a complete Python dashboard, rather than a screenshot or token integration.
- Next.js is an additional responsive interface using the same backend contracts.
- Source provenance and synthetic data disclosures are visible to users.
- Optional LLM summarization is isolated, uses server-side secrets and treats reviews as untrusted content.
- Validation, rate limiting, request-size limits, security headers, structured logs, CI workflows and dependency update automation are included.
- A single Render Docker configuration is included to meet the one-platform demo constraint.

## Limits and honest status
Public store availability can vary. VADER is English-centric; topic/issue matching is rules-based. The free Render filesystem is ephemeral, so SQLite data can be lost on spin-down/restart/redeploy. The current app does not have user authentication; submit only public or synthetic feedback. A successful cloud deployment and public demo URL must be verified in the owner's Render account before they are claimed.
