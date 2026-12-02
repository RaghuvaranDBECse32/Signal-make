from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from signal_core.service import FeedbackService

from ..deps import get_service

router = APIRouter(tags=["health"])


@router.get("/healthz", summary="Liveness probe")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/readyz", summary="Readiness probe (checks the database)")
def readyz(service: FeedbackService = Depends(get_service)) -> dict[str, Any]:
    db_ok = service.repo.ping()
    return {"status": "ok" if db_ok else "degraded", "database": db_ok, "config": service.settings.public_dict()}
