"""Safe CSV survey import: size/row limits, binary rejection, flexible headers."""

from __future__ import annotations

import io

import pandas as pd

from .models import SOURCE_CSV
from .normalize import ValidationReport, normalize_with_report
from .security import ValidationError, reject_binary_upload

TEXT_ALIASES = ("text", "review", "comment", "feedback", "content", "response")
DATE_ALIASES = ("date", "at", "timestamp", "created", "created_at", "submitted")
RATING_ALIASES = ("rating", "score", "stars")


class CsvImportError(ValidationError):
    """The uploaded CSV could not be imported."""


def _pick(columns: dict[str, str], aliases: tuple[str, ...]) -> str | None:
    for alias in aliases:
        if alias in columns:
            return columns[alias]
    return None


def parse_csv_bytes(
    data: bytes,
    *,
    max_bytes: int,
    max_rows: int,
    source: str = SOURCE_CSV,
    origin: str = "upload",
) -> tuple[pd.DataFrame, ValidationReport]:
    """Parse and validate an uploaded CSV. Never evaluates content; rows are data only."""
    if not data:
        raise CsvImportError("The uploaded file is empty")
    if len(data) > max_bytes:
        raise CsvImportError(f"File is larger than the {max_bytes // 1024} KB limit")
    try:
        reject_binary_upload(data[:512])
    except ValidationError as exc:
        raise CsvImportError(str(exc)) from exc
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CsvImportError("CSV must be UTF-8 encoded") from exc

    try:
        frame = pd.read_csv(
            io.StringIO(text), dtype=str, keep_default_na=False, nrows=max_rows + 1, on_bad_lines="skip"
        )
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise CsvImportError(f"Could not parse CSV: {exc}") from exc
    if len(frame) > max_rows:
        raise CsvImportError(f"CSV has more than {max_rows} rows; split the file and retry")

    columns = {str(c).strip().lower(): c for c in frame.columns}
    text_col = _pick(columns, TEXT_ALIASES)
    date_col = _pick(columns, DATE_ALIASES)
    rating_col = _pick(columns, RATING_ALIASES)
    if text_col is None or date_col is None:
        raise CsvImportError("CSV needs a 'text' column and a 'date' column; 'rating' is optional")

    ratings = frame[rating_col] if rating_col else pd.Series([None] * len(frame))
    rows = list(zip(frame[text_col], frame[date_col], ratings, strict=True))
    result, report = normalize_with_report(rows, source, origin)
    if result.empty:
        raise CsvImportError("No usable rows: every row had empty text or an invalid date")
    return result, report
