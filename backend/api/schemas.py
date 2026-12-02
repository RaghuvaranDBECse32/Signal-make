"""Pydantic data contracts shared by every client (Next.js, Streamlit, tests)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from signal_core.security import safe_icon_url, sanitize_text

DATASET_ID_PATTERN = r"^[0-9a-f]{32}$"
Sentiment = Literal["Positive", "Neutral", "Negative"]


class AppInfo(BaseModel):
    name: str = Field("", max_length=200)
    developer: str = Field("", max_length=200)
    store: str = Field("", max_length=40)
    app_id: str = Field("", max_length=150)
    icon: str = Field("", max_length=500)
    rating: float | None = Field(None, ge=0, le=5)
    store_url: str = Field("", max_length=500)
    synthetic: bool = False

    @field_validator("name", "developer", "store", "app_id", mode="before")
    @classmethod
    def _clean(cls, v: object) -> str:
        return sanitize_text(v, 200)

    @field_validator("icon", mode="before")
    @classmethod
    def _icon(cls, v: object) -> str:
        return safe_icon_url(v)

    @field_validator("store_url", mode="before")
    @classmethod
    def _store_url(cls, v: object) -> str:
        text = str(v or "")
        return text if text.startswith(("https://play.google.com/", "https://apps.apple.com/")) else ""


class SearchResponse(BaseModel):
    results: list[AppInfo]
    warnings: list[str] = []


class CollectRequest(BaseModel):
    google_app_id: str | None = Field(None, max_length=150)
    apple_app_id: str | None = Field(None, max_length=15)
    country: str = Field("us", min_length=2, max_length=2)
    limit: int = Field(100, ge=10, le=2000)
    dataset_id: str | None = Field(None, pattern=DATASET_ID_PATTERN)
    app: AppInfo | None = None


class SourceStatusOut(BaseModel):
    source: str
    status: Literal["ok", "empty", "failed"]
    count: int
    origin: Literal["live", "cached"] | None = None
    message: str | None = None


class CollectResponse(BaseModel):
    dataset_id: str | None
    added: int
    total: int
    sources: list[SourceStatusOut]


class DatasetMeta(BaseModel):
    id: str
    label: Literal["live", "cached", "synthetic", "upload"]
    created_at: str
    updated_at: str
    review_count: int
    app: AppInfo


class UploadResponse(BaseModel):
    dataset_id: str
    added: int
    received: int
    dropped_empty_text: int
    dropped_bad_date: int
    dropped_duplicates: int
    invalid_ratings: int


class ReviewOut(BaseModel):
    review_id: str
    text: str
    date: str
    rating: float | None
    source: str
    origin: Literal["live", "cached", "synthetic", "upload"]
    score: float
    sentiment: Sentiment
    strength: float
    topics: list[str]


class ReviewPage(BaseModel):
    items: list[ReviewOut]
    total: int
    page: int
    page_size: int
    pages: int


class DistributionItem(BaseModel):
    sentiment: Sentiment
    count: int
    share: float


class TrendPoint(BaseModel):
    date: str
    mean: float
    count: int


class TrendSummary(BaseModel):
    direction: Literal["improving", "declining", "stable", "insufficient_data"]
    delta: float | None
    recent_mean: float | None
    previous_mean: float | None


class IssueItem(BaseModel):
    issue: str
    frequency: int
    severity: float
    severity_label: Literal["High", "Medium", "Low"]
    avg_intensity: float
    share_of_negative: float
    priority: float


class FeatureExample(BaseModel):
    text: str
    date: str
    source: str
    rating: float | None


class FeatureRequests(BaseModel):
    count: int
    examples: list[FeatureExample]


class DateRange(BaseModel):
    start: str | None
    end: str | None


class Provenance(BaseModel):
    by_origin: dict[str, int]
    by_source: dict[str, int]
    includes_synthetic: bool


class AnalyticsResponse(BaseModel):
    total: int
    average_rating: float | None
    rated_reviews: int
    date_range: DateRange
    distribution: list[DistributionItem]
    trend: list[TrendPoint]
    trend_summary: TrendSummary
    issues: list[IssueItem]
    feature_requests: FeatureRequests
    provenance: Provenance
    sentiment_note: str


class SummaryResponse(BaseModel):
    ai_generated: bool
    provider: Literal["groq", "rule-based"]
    model: str | None
    headline: str
    themes: list[str]
    recommendations: list[str]
    verified_facts: dict[str, object]
    disclaimer: str
    injection_signals: int
    warning: str | None = None


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody
