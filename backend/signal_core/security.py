"""Input validation and output-neutralisation helpers (SSRF, CSV injection, XSS, prompts)."""

from __future__ import annotations

import re
import unicodedata
from typing import Any
from urllib.parse import urlparse

from .models import MAX_TEXT_CHARS, SUPPORTED_COUNTRIES

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_GOOGLE_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+$")
_APPLE_ID = re.compile(r"^\d{3,15}$")
_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

# Hosts whose icons we are willing to hand to a browser. Anything else is dropped,
# which blocks javascript:/data: URLs and third-party tracking pixels.
ICON_HOST_SUFFIXES = (
    "mzstatic.com",
    "googleusercontent.com",
    "ggpht.com",
    "gstatic.com",
)

# Binary signatures that must never be accepted as a "CSV".
_BINARY_SIGNATURES = (b"PK\x03\x04", b"%PDF", b"MZ", b"\x7fELF", b"\x89PNG", b"GIF8", b"\xff\xd8\xff")


class ValidationError(ValueError):
    """User-supplied input failed validation."""


def sanitize_text(value: Any, max_chars: int = MAX_TEXT_CHARS) -> str:
    """Normalise to NFC, drop control characters, collapse whitespace, cap length."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = _CONTROL_CHARS.sub("", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\s*\n\s*", "\n", text).strip()
    return text[:max_chars]


def neutralize_csv_cell(value: Any) -> Any:
    """Prefix spreadsheet formulas so Excel/Sheets treat them as plain text (CSV injection)."""
    if isinstance(value, str) and value.startswith(_CSV_FORMULA_PREFIXES):
        return "'" + value
    return value


def validate_country(country: str) -> str:
    code = str(country or "").strip().lower()
    if code not in SUPPORTED_COUNTRIES:
        raise ValidationError(f"Unsupported country {country!r}. Choose one of: {', '.join(SUPPORTED_COUNTRIES)}")
    return code


def validate_google_id(app_id: str) -> str:
    value = str(app_id or "").strip()
    if len(value) > 150 or not _GOOGLE_ID.match(value):
        raise ValidationError("Google Play IDs look like 'com.example.app'")
    return value


def validate_apple_id(app_id: str) -> str:
    value = str(app_id or "").strip()
    if not _APPLE_ID.match(value):
        raise ValidationError("Apple App Store IDs are numeric (for example 324684580)")
    return value


def safe_icon_url(url: Any) -> str:
    """Return the URL only if it is https and hosted on an approved image CDN."""
    if not isinstance(url, str) or not url:
        return ""
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not host:
        return ""
    if any(host == s or host.endswith("." + s) for s in ICON_HOST_SUFFIXES):
        return url.strip()
    return ""


def reject_binary_upload(head: bytes) -> None:
    """Reject uploads that are obviously not text (archives, executables, images, PDFs)."""
    if b"\x00" in head:
        raise ValidationError("File contains binary data and is not a CSV")
    if head.startswith(_BINARY_SIGNATURES):
        raise ValidationError("File looks like a binary format, not a CSV")


_ROLE_MARKERS = re.compile(r"(?i)<\|[^|>]*\|>|\[/?(?:INST|SYS)\]|^\s*(?:system|assistant)\s*:", re.M)
_INJECTION_HINTS = re.compile(
    r"(?i)ignore (?:all |any )?(?:previous|prior|above) (?:instructions|prompts)|disregard (?:the )?(?:system|previous)|"
    r"you are now|reveal (?:your|the) (?:system )?prompt|act as (?:an? )?(?:different|new)"
)


def neutralize_prompt_text(value: Any, max_chars: int = 240) -> str:
    """Make untrusted review text safer to embed as *data* in an LLM prompt.

    This reduces, but cannot eliminate, prompt-injection risk. The prompt builder
    additionally JSON-encodes excerpts and instructs the model to treat them as data.
    """
    text = sanitize_text(value, max_chars * 2).replace("\n", " ")
    text = _ROLE_MARKERS.sub("", text).replace("```", "'''")
    return text[:max_chars].strip()


def count_injection_signals(texts: list[str]) -> int:
    return sum(1 for t in texts if _INJECTION_HINTS.search(t or ""))
