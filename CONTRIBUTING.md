# Contributing
1. Branch from `main` (`feat/...`, `fix/...`); keep commits small with conventional messages.
2. Business logic goes in `backend/signal_core` only; UIs must not re-implement it.
3. Before pushing: ruff, mypy, pytest (backend); lint, typecheck, test, build (web).
4. Never commit secrets (`.env` is ignored). Mocked tests live in `tests/unit|api`; network tests carry `@pytest.mark.live`.
5. Do not record test or deployment results you have not actually produced.
