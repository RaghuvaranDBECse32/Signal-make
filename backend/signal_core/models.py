"""Shared constants and data-contract vocabulary."""

from __future__ import annotations

SENTIMENTS: tuple[str, ...] = ("Positive", "Neutral", "Negative")

# Where a row's data came from. "live" = fetched from a store just now,
# "cached" = served from the short-lived provider cache, "synthetic" = bundled
# demo data, "upload" = user-supplied CSV.
ORIGINS: tuple[str, ...] = ("live", "cached", "synthetic", "upload")

SOURCE_GOOGLE = "Google Play"
SOURCE_APPLE = "Apple App Store"
SOURCE_CSV = "CSV"
SOURCE_DEMO = "Synthetic demo"
SOURCES: tuple[str, ...] = (SOURCE_GOOGLE, SOURCE_APPLE, SOURCE_CSV, SOURCE_DEMO)

REVIEW_COLUMNS: list[str] = ["review_id", "text", "date", "rating", "source", "origin"]
ANALYSIS_COLUMNS: list[str] = ["score", "sentiment", "strength", "topics"]
ALL_COLUMNS: list[str] = REVIEW_COLUMNS + ANALYSIS_COLUMNS

MAX_TEXT_CHARS = 2000
MIN_REVIEW_DATE = "2008-01-01"  # Apple App Store launched in 2008.

SUPPORTED_COUNTRIES: dict[str, str] = {
    "in": "India",
    "us": "United States",
    "gb": "United Kingdom",
    "ca": "Canada",
    "au": "Australia",
    "de": "Germany",
    "fr": "France",
    "jp": "Japan",
    "br": "Brazil",
    "sg": "Singapore",
}

SENTIMENT_NOTE = (
    "Sentiment labels come from the VADER lexicon model. 'Strength' is the VADER "
    "score component for the assigned label; it is not a calibrated probability."
)
