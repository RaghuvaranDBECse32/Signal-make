from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from signal_core.service import FeedbackService

from ..deps import get_service
from ..schemas import AppInfo, SearchResponse

router = APIRouter(prefix="/api/v1/apps", tags=["applications"])


@router.get("/search", response_model=SearchResponse, summary="Search apps by name, store URL or ID")
def search_apps(
    q: Annotated[str, Query(min_length=2, max_length=200, description="App name, store URL, package ID or numeric App Store ID")],
    country: Annotated[str, Query(min_length=2, max_length=2)] = "us",
    limit: Annotated[int, Query(ge=1, le=15)] = 8,
    service: FeedbackService = Depends(get_service),
) -> SearchResponse:
    outcome = service.search_apps(q, country, limit)
    if outcome.all_failed:
        raise HTTPException(502, "Both app store catalogs are unreachable right now. Retry, or enter an ID under Advanced settings.")
    return SearchResponse(results=[AppInfo(**r) for r in outcome.results], warnings=outcome.warnings)
