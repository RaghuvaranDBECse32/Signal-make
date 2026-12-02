"""Application factory."""

from __future__ import annotations

import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from signal_core import __version__
from signal_core.config import Settings
from signal_core.http import ProviderError
from signal_core.ratelimit import SlidingWindowLimiter
from signal_core.security import ValidationError
from signal_core.service import FeedbackService
from signal_core.storage import DatasetNotFound, Repository

from .logging_config import configure_logging
from .middleware import BodySizeLimitMiddleware, RateLimitMiddleware, RequestLogMiddleware, SecurityHeadersMiddleware
from .routes import apps, datasets, health

DESCRIPTION = (
    "Shared backend for the Signal Next.js app and the Streamlit analytics dashboard. "
    "Both clients consume exactly these contracts. Live, cached, upload and synthetic data "
    "are always labelled via the `origin` field."
)


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


def create_app(settings: Settings | None = None, service: FeedbackService | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    log = configure_logging(settings.log_level)
    service = service or FeedbackService(settings, Repository(settings.database_url))

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        removed = service.repo.delete_expired(settings.dataset_ttl_days)
        log.log(logging.INFO, "startup", extra={"path": f"expired_datasets_removed={removed}"})
        try:
            yield
        finally:
            service.repo.close()

    app = FastAPI(
        title="Signal 2.0 API",
        version=__version__,
        description=DESCRIPTION,
        lifespan=lifespan,
        root_path=os.environ.get("SIGNAL_ROOT_PATH", ""),
    )
    app.state.service = service
    app.state.settings = settings

    # Order matters: last added runs first (outermost).
    app.add_middleware(SecurityHeadersMiddleware, production=settings.is_production)
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.max_upload_bytes + 64 * 1024)
    app.add_middleware(RateLimitMiddleware, limiter=SlidingWindowLimiter(settings.rate_limit_per_minute), trust_proxy=settings.trust_proxy)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
        expose_headers=["Content-Disposition", "X-Request-ID"],
        max_age=600,
    )
    app.add_middleware(RequestLogMiddleware, trust_proxy=settings.trust_proxy)

    @app.exception_handler(DatasetNotFound)
    async def _not_found(_: Request, __: DatasetNotFound) -> JSONResponse:
        return _error(404, "dataset_not_found", "Dataset not found. It may have expired; collect or upload feedback again.")

    @app.exception_handler(ValidationError)
    async def _invalid(_: Request, exc: ValidationError) -> JSONResponse:
        return _error(422, "invalid_input", str(exc))

    @app.exception_handler(ValueError)
    async def _value_error(_: Request, exc: ValueError) -> JSONResponse:
        return _error(422, "invalid_input", str(exc))

    @app.exception_handler(ProviderError)
    async def _provider(_: Request, exc: ProviderError) -> JSONResponse:
        return _error(502, "provider_error", str(exc)[:200])

    @app.exception_handler(RequestValidationError)
    async def _request_invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else {}
        where = ".".join(str(p) for p in first.get("loc", []) if p != "body")
        return _error(422, "invalid_input", f"{where}: {first.get('msg', 'invalid request')}".strip(": "))

    app.include_router(health.router)
    app.include_router(apps.router)
    app.include_router(datasets.router)
    return app
