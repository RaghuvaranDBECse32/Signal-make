"""Topic taxonomy: recurring complaint themes and feature-request detection."""

from __future__ import annotations

import re

import pandas as pd

# severity: relative business impact weight used when prioritising issues.
ISSUE_THEMES: dict[str, dict[str, object]] = {
    "Payments": {
        "severity": 3.0,
        "pattern": r"\b(?:payment|payments|refund|refunds|charged|overcharged|billing|subscription|paid|money)\b",
    },
    "Login": {
        "severity": 3.0,
        "pattern": r"\b(?:login|log in|logged out|password|sign in|signin|otp|verification|2fa)\b",
    },
    "Bugs": {
        "severity": 2.5,
        "pattern": r"\b(?:bug|bugs|error|errors|broken|not working|doesn't work|doesnt work|glitch|glitches|failed|fails)\b",
    },
    "Performance": {
        "severity": 2.0,
        "pattern": r"\b(?:slow|lag|laggy|freeze|freezes|frozen|loading|crash|crashes|crashing|unresponsive|battery drain)\b",
    },
    "Connectivity": {
        "severity": 2.0,
        "pattern": r"\b(?:network|offline|connection|internet|sync|syncing)\b",
    },
    "Usability": {
        "severity": 1.0,
        "pattern": r"\b(?:confusing|interface|navigation|hard to use|cluttered|unintuitive)\b",
    },
}

_COMPILED = {name: re.compile(str(t["pattern"]), re.IGNORECASE) for name, t in ISSUE_THEMES.items()}

FEATURE_REQUEST_RE = re.compile(
    r"\b(?:please add|please make|wish (?:it|there|you)|would be (?:nice|great|good|awesome)|should have|"
    r"can you add|could you add|need(?:s)? (?:a|an|to be able)|is missing|are missing|add support|hope you|"
    r"feature request|would love|it would help|no option to|lack(?:s)? of)\b",
    re.IGNORECASE,
)


def severity_label(weight: float) -> str:
    if weight >= 3.0:
        return "High"
    if weight >= 2.0:
        return "Medium"
    return "Low"


def topics_for_text(text: str) -> list[str]:
    found = [name for name, rx in _COMPILED.items() if rx.search(text)]
    if FEATURE_REQUEST_RE.search(text):
        found.append("Feature request")
    return found


def assign_topics(df: pd.DataFrame) -> pd.DataFrame:
    """Add a ``topics`` column holding a ';'-joined list (empty string when none)."""
    out = df.copy()
    out["topics"] = [";".join(topics_for_text(str(t))) for t in out["text"]]
    return out
