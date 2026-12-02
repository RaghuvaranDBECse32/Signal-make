"""Normalise raw feedback rows into the unified review schema with validation."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

import pandas as pd

from .models import MIN_REVIEW_DATE, REVIEW_COLUMNS
from .security import sanitize_text


@dataclass
class ValidationReport:
    received: int = 0
    kept: int = 0
    dropped_empty_text: int = 0
    dropped_bad_date: int = 0
    dropped_duplicates: int = 0
    invalid_ratings: int = 0

    def as_dict(self) -> dict[str, int]:
        return dict(self.__dict__)


def empty_reviews() -> pd.DataFrame:
    frame = pd.DataFrame({c: [] for c in REVIEW_COLUMNS})
    frame["date"] = pd.to_datetime(frame["date"])
    frame["rating"] = pd.to_numeric(frame["rating"])
    return frame


def review_id(source: str, date: pd.Timestamp, text: str) -> str:
    digest = hashlib.sha256(f"{source}|{date.isoformat()}|{text.casefold()}".encode()).hexdigest()
    return digest[:16]


def normalize_with_report(
    rows: Iterable[Sequence[Any]],
    source: str,
    origin: str,
    *,
    now: pd.Timestamp | None = None,
) -> tuple[pd.DataFrame, ValidationReport]:
    """Validate rows of ``(text, date, rating)`` and drop anything unusable.

    Dropped: blank text, unparseable / pre-2008 / future dates. Ratings outside 1-5
    become missing (not clamped) and are counted. Duplicates are removed by a stable
    hash of source + timestamp + case-folded text.
    """
    data = list(rows)
    report = ValidationReport(received=len(data))
    if not data:
        return empty_reviews(), report

    now = now if now is not None else pd.Timestamp.now(tz="UTC").tz_localize(None)
    frame = pd.DataFrame(data, columns=["text", "date", "rating"])

    frame["text"] = [sanitize_text(v) for v in frame["text"]]
    blank = frame["text"].eq("")
    report.dropped_empty_text = int(blank.sum())
    frame = frame.loc[~blank].copy()

    parsed = pd.to_datetime(frame["date"], errors="coerce", utc=True)
    frame["date"] = parsed.dt.tz_convert(None)
    lower = pd.Timestamp(MIN_REVIEW_DATE)
    upper = now + pd.Timedelta(days=1)
    bad_date = frame["date"].isna() | (frame["date"] < lower) | (frame["date"] > upper)
    report.dropped_bad_date = int(bad_date.sum())
    frame = frame.loc[~bad_date].copy()

    rating = pd.to_numeric(frame["rating"], errors="coerce")
    invalid = frame["rating"].notna() & (rating.isna() | ~rating.between(1, 5))
    report.invalid_ratings = int(invalid.sum())
    frame["rating"] = rating.where(rating.between(1, 5))

    frame["source"] = source
    frame["origin"] = origin
    frame["review_id"] = [review_id(source, d, t) for d, t in zip(frame["date"], frame["text"], strict=True)]
    before = len(frame)
    frame = frame.drop_duplicates("review_id").reset_index(drop=True)
    report.dropped_duplicates = before - len(frame)
    report.kept = len(frame)
    if frame.empty:
        return empty_reviews(), report
    return frame[REVIEW_COLUMNS], report


def normalize(rows: Iterable[Sequence[Any]], source: str, origin: str = "live") -> pd.DataFrame:
    return normalize_with_report(rows, source, origin)[0]
