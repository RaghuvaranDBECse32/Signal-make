from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from fastapi.responses import JSONResponse

from signal_core.analysis import ReviewFilters, apply_filters, review_page
from signal_core.service import FeedbackService

from ..deps import DatasetId, get_filters, get_service
from ..schemas import (
    DATASET_ID_PATTERN,
    AnalyticsResponse,
    CollectRequest,
    CollectResponse,
    DatasetMeta,
    ReviewPage,
    SummaryResponse,
    UploadResponse,
)

router = APIRouter(prefix="/api/v1/datasets", tags=["datasets"])
Service = Annotated[FeedbackService, Depends(get_service)]
Filters = Annotated[ReviewFilters, Depends(get_filters)]


def _meta(service: FeedbackService, dataset_id: str) -> DatasetMeta:
    return DatasetMeta(**service.repo.get_dataset(dataset_id))


@router.post("/collect", response_model=CollectResponse, summary="Collect live reviews from the selected stores")
def collect(body: CollectRequest, service: Service) -> CollectResponse | JSONResponse:
    result = service.collect(
        google_app_id=body.google_app_id,
        apple_app_id=body.apple_app_id,
        country=body.country,
        limit=body.limit,
        dataset_id=body.dataset_id,
        app=body.app.model_dump() if body.app else None,
    )
    payload = CollectResponse(**result.as_dict())
    if not result.any_success:
        # Nothing new was collected; any existing dataset is untouched (see dataset_id/total).
        return JSONResponse(
            status_code=502,
            content={
                "error": {"code": "no_reviews_collected", "message": "No source returned usable reviews. Existing results were preserved."},
                **payload.model_dump(),
            },
        )
    return payload


@router.post("/demo", response_model=DatasetMeta, status_code=201, summary="Create a clearly-labelled synthetic demo dataset")
def demo(service: Service) -> DatasetMeta:
    return _meta(service, service.create_demo())


@router.post("/upload", response_model=UploadResponse, status_code=201, summary="Import a survey CSV (text, date, optional rating)")
async def upload(
    service: Service,
    file: Annotated[UploadFile, File(description="CSV file")],
    dataset_id: Annotated[str | None, Form(pattern=DATASET_ID_PATTERN)] = None,
) -> UploadResponse:
    name = (file.filename or "").lower()
    if not name.endswith(".csv"):
        raise HTTPException(415, "Only .csv files are accepted")
    limit = service.settings.max_upload_bytes
    data = await file.read(limit + 1)  # bounded read: never buffer more than limit + 1 byte
    if len(data) > limit:
        raise HTTPException(413, f"File is larger than the {limit // 1024} KB limit")
    new_id, added, report = service.import_csv(data, dataset_id=dataset_id)
    return UploadResponse(dataset_id=new_id, added=added, **report.as_dict())


@router.get("/{dataset_id}", response_model=DatasetMeta, summary="Dataset metadata")
def get_dataset(dataset_id: DatasetId, service: Service) -> DatasetMeta:
    return _meta(service, dataset_id)


@router.get("/{dataset_id}/reviews", response_model=ReviewPage, summary="Filtered, paginated reviews")
def reviews(
    dataset_id: DatasetId,
    service: Service,
    filters: Filters,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    sort: Literal["newest", "oldest", "most_negative", "most_positive"] = "newest",
) -> dict[str, object]:
    df = apply_filters(service.repo.get_reviews(dataset_id), filters)
    return review_page(df, page=page, page_size=page_size, sort=sort)


@router.get("/{dataset_id}/analytics", response_model=AnalyticsResponse, summary="Shared analytics for the filtered data")
def analytics(dataset_id: DatasetId, service: Service, filters: Filters) -> dict[str, object]:
    return service.analytics(dataset_id, filters)


@router.post("/{dataset_id}/summary", response_model=SummaryResponse, summary="Executive summary (AI if Groq is configured)")
def summary(dataset_id: DatasetId, service: Service, filters: Filters) -> dict[str, object]:
    return service.summary(dataset_id, filters)


@router.get("/{dataset_id}/report.pdf", summary="Weekly PDF report", response_class=Response, responses={200: {"content": {"application/pdf": {}}}})
def report_pdf(dataset_id: DatasetId, service: Service, filters: Filters) -> Response:
    return Response(
        service.pdf(dataset_id, filters),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="signal-weekly-report.pdf"'},
    )


@router.get("/{dataset_id}/export.csv", summary="Analysed CSV export", response_class=Response, responses={200: {"content": {"text/csv": {}}}})
def export_csv(dataset_id: DatasetId, service: Service, filters: Filters) -> Response:
    return Response(
        service.csv(dataset_id, filters),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="signal-feedback.csv"'},
    )
