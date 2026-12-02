"""FastAPI dependencies: service access and filter parsing/validation."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import HTTPException, Path, Query, Request

from signal_core.analysis import ReviewFilters
from signal_core.models import SENTIMENTS, SOURCES
from signal_core.service import FeedbackService

from .schemas import DATASET_ID_PATTERN

DatasetId = Annotated[str, Path(pattern=DATASET_ID_PATTERN, description="32-character dataset identifier")]


def get_service(request: Request) -> FeedbackService:
    service: FeedbackService = request.app.state.service
    return service


def get_filters(
    sources: Annotated[list[str] | None, Query(description="Repeat to include several sources")] = None,
    sentiments: Annotated[list[str] | None, Query()] = None,
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
    rating_min: Annotated[int | None, Query(ge=1, le=5)] = None,
    rating_max: Annotated[int | None, Query(ge=1, le=5)] = None,
    q: Annotated[str, Query(max_length=100, description="Case-insensitive review text search")] = "",
) -> ReviewFilters:
    if sentiments and any(s not in SENTIMENTS for s in sentiments):
        raise HTTPException(422, f"sentiments must be a subset of {list(SENTIMENTS)}")
    if sources and any(s not in SOURCES for s in sources):
        raise HTTPException(422, f"sources must be a subset of {list(SOURCES)}")
    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "date_from must not be after date_to")
    if rating_min and rating_max and rating_min > rating_max:
        raise HTTPException(422, "rating_min must not exceed rating_max")
    return ReviewFilters(
        sources=tuple(sources) if sources else None,
        sentiments=tuple(sentiments) if sentiments else None,
        date_from=date_from,
        date_to=date_to,
        rating_min=rating_min,
        rating_max=rating_max,
        query=q,
    )
