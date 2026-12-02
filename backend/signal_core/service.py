"""Application service: the single orchestration layer used by the API."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

import pandas as pd

from .analysis import ReviewFilters, apply_filters, build_analytics
from .cache import TTLCache
from .config import Settings
from .csv_import import parse_csv_bytes
from .discovery import AppDiscovery, SearchOutcome
from .http import HttpClient
from .models import SOURCE_APPLE, SOURCE_GOOGLE
from .normalize import ValidationReport, normalize_with_report
from .providers import ReviewProvider
from .providers.apple import AppleProvider
from .providers.google_play import GooglePlayProvider
from .reports import export_csv, weekly_pdf
from .security import ValidationError, validate_apple_id, validate_country, validate_google_id
from .sentiment import Scorer, classify
from .storage import Repository
from .summarizer import generate_summary
from .synthetic import synthetic_reviews


@dataclass
class SourceStatus:
    source: str
    status: str  # ok | empty | failed
    count: int = 0
    origin: str | None = None  # live | cached
    message: str | None = None


@dataclass
class CollectResult:
    dataset_id: str | None
    statuses: list[SourceStatus] = field(default_factory=list)
    added: int = 0
    total: int = 0

    @property
    def any_success(self) -> bool:
        return any(s.status == "ok" for s in self.statuses)

    def as_dict(self) -> dict[str, Any]:
        return {**{k: v for k, v in asdict(self).items() if k != "statuses"}, "sources": [asdict(s) for s in self.statuses]}


class FeedbackService:
    def __init__(
        self,
        settings: Settings,
        repo: Repository,
        *,
        http: Any | None = None,
        cache: TTLCache | None = None,
        providers: dict[str, ReviewProvider] | None = None,
        discovery: AppDiscovery | None = None,
        scorer: Scorer | None = None,
    ):
        self.settings = settings
        self.repo = repo
        self.http = http or HttpClient(timeout=settings.http_timeout_seconds)
        self.cache = cache or TTLCache(settings.cache_ttl_seconds)
        retries = settings.http_max_retries
        timeout = settings.http_timeout_seconds
        self.providers: dict[str, ReviewProvider] = providers or {
            SOURCE_GOOGLE: GooglePlayProvider(timeout=timeout, retries=retries),
            SOURCE_APPLE: AppleProvider(self.http, retries=retries),
        }
        self.discovery = discovery or AppDiscovery(self.http, timeout=timeout, retries=retries)
        self._scorer = scorer

    # -- discovery -------------------------------------------------------------
    def search_apps(self, query: str, country: str, limit: int = 8) -> SearchOutcome:
        return self.discovery.search(query, country, limit)

    # -- collection ------------------------------------------------------------
    def collect(
        self,
        *,
        google_app_id: str | None,
        apple_app_id: str | None,
        country: str,
        limit: int,
        dataset_id: str | None = None,
        app: dict[str, Any] | None = None,
    ) -> CollectResult:
        country = validate_country(country)
        if not 10 <= limit <= self.settings.max_reviews_per_source:
            raise ValidationError(f"limit must be between 10 and {self.settings.max_reviews_per_source}")
        tasks: list[tuple[str, str]] = []
        if google_app_id:
            tasks.append((SOURCE_GOOGLE, validate_google_id(google_app_id)))
        if apple_app_id:
            tasks.append((SOURCE_APPLE, validate_apple_id(apple_app_id)))
        if not tasks:
            raise ValidationError("Provide a Google Play package ID, an Apple App Store ID, or both")
        if dataset_id:
            self.repo.get_dataset(dataset_id)  # fail early with DatasetNotFound

        statuses: list[SourceStatus] = []
        frames: list[pd.DataFrame] = []
        for source, app_id in tasks:
            status, frame = self._collect_one(source, app_id, country, limit)
            statuses.append(status)
            if frame is not None:
                frames.append(frame)

        if not frames:
            total = self.repo.get_dataset(dataset_id)["review_count"] if dataset_id else 0
            return CollectResult(dataset_id, statuses, 0, total)

        analysed = classify(pd.concat(frames, ignore_index=True), self._scorer)
        if dataset_id is None:
            label = "live" if any(s.origin == "live" for s in statuses) else "cached"
            dataset_id = self.repo.create_dataset(app or {}, label)
        elif app:
            self.repo.update_app(dataset_id, app)
        added = self.repo.add_reviews(dataset_id, analysed)
        return CollectResult(dataset_id, statuses, added, self.repo.get_dataset(dataset_id)["review_count"])

    def _collect_one(self, source: str, app_id: str, country: str, limit: int) -> tuple[SourceStatus, pd.DataFrame | None]:
        key = (source, app_id, country, limit)
        rows = self.cache.get(key)
        origin = "cached"
        if rows is None:
            origin = "live"
            try:
                rows = self.providers[source].fetch(app_id, country, limit)
            except Exception as exc:  # one failing provider must not discard the others
                return SourceStatus(source, "failed", 0, None, _safe_message(exc)), None
            self.cache.set(key, rows)
        frame, _ = normalize_with_report(rows, source, origin)
        if frame.empty:
            return SourceStatus(source, "empty", 0, origin, "The store returned no usable reviews."), None
        return SourceStatus(source, "ok", len(frame), origin), frame

    # -- CSV and demo ------------------------------------------------------------
    def import_csv(self, data: bytes, *, dataset_id: str | None = None, app: dict[str, Any] | None = None) -> tuple[str, int, ValidationReport]:
        frame, report = parse_csv_bytes(data, max_bytes=self.settings.max_upload_bytes, max_rows=self.settings.max_upload_rows)
        analysed = classify(frame, self._scorer)
        if dataset_id is None:
            dataset_id = self.repo.create_dataset(app or {"name": "Uploaded survey feedback", "developer": "CSV upload"}, "upload")
        else:
            self.repo.get_dataset(dataset_id)
        added = self.repo.add_reviews(dataset_id, analysed)
        return dataset_id, added, report

    def create_demo(self) -> str:
        analysed = classify(synthetic_reviews(), self._scorer)
        app = {"name": "Synthetic demo app", "developer": "Generated sample data", "synthetic": True}
        dataset_id = self.repo.create_dataset(app, "synthetic")
        self.repo.add_reviews(dataset_id, analysed)
        return dataset_id

    # -- reading ---------------------------------------------------------------
    def frame(self, dataset_id: str, filters: ReviewFilters | None = None) -> pd.DataFrame:
        df = self.repo.get_reviews(dataset_id)
        return apply_filters(df, filters) if filters else df

    def analytics(self, dataset_id: str, filters: ReviewFilters | None = None) -> dict[str, Any]:
        return build_analytics(self.frame(dataset_id, filters))

    def summary(self, dataset_id: str, filters: ReviewFilters | None = None) -> dict[str, Any]:
        df = self.frame(dataset_id, filters)
        return generate_summary(build_analytics(df), df, self.settings, self.http)

    def pdf(self, dataset_id: str, filters: ReviewFilters | None = None) -> bytes:
        df = self.frame(dataset_id, filters)
        app_name = str(self.repo.get_dataset(dataset_id)["app"].get("name") or "Selected application")
        return weekly_pdf(df, app_name=app_name, summary=self.summary(dataset_id, filters))

    def csv(self, dataset_id: str, filters: ReviewFilters | None = None) -> bytes:
        return export_csv(self.frame(dataset_id, filters))


def _safe_message(exc: Exception) -> str:
    """Short, non-sensitive failure description for the UI and logs."""
    text = str(exc).strip() or type(exc).__name__
    return text[:200]
