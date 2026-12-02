from __future__ import annotations

import pytest

from signal_core.config import Settings
from signal_core.csv_import import parse_csv_bytes
from signal_core.sentiment import classify

NEGATIVE_WORDS = ("error", "slow", "failed", "broken", "crash", "awful", "terrible")


def fake_scorer(text: str) -> dict[str, float]:
    bad = any(w in text.lower() for w in NEGATIVE_WORDS)
    return {"compound": -0.8 if bad else 0.7, "neg": 0.8 if bad else 0.0, "pos": 0.0 if bad else 0.7, "neu": 0.2}


SAMPLE_CSV = b"""text,date,rating
Great app and excellent service,2026-11-20,5
Login error and terrible experience,2026-11-21,1
The app is slow and crashes,2026-11-22,1
Payment failed and refund is awful,2026-11-23,1
Good music and easy navigation,2026-11-24,5
The app is installed,2026-11-25,3
"""


@pytest.fixture
def scorer():
    return fake_scorer


@pytest.fixture
def settings():
    return Settings(env="test", database_url="sqlite:///:memory:", cache_ttl_seconds=60)


@pytest.fixture
def sample_df():
    frame, _ = parse_csv_bytes(SAMPLE_CSV, max_bytes=10**6, max_rows=100)
    return classify(frame, fake_scorer)
