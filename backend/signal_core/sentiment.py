"""Sentiment classification (VADER) with an injectable scorer for testing."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pandas as pd

from .analysis_topics import assign_topics

Scorer = Callable[[str], dict[str, float]]

POSITIVE_THRESHOLD = 0.05
NEGATIVE_THRESHOLD = -0.05
_COMPONENT = {"Positive": "pos", "Negative": "neg", "Neutral": "neu"}


class SentimentUnavailable(RuntimeError):
    """The VADER package is not installed."""


def vader_scorer() -> Scorer:
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    except ImportError as exc:  # pragma: no cover - exercised only without the dependency
        raise SentimentUnavailable("Install vaderSentiment to enable sentiment analysis") from exc
    analyzer = SentimentIntensityAnalyzer()
    return analyzer.polarity_scores


def label_for(compound: float) -> str:
    if compound >= POSITIVE_THRESHOLD:
        return "Positive"
    if compound <= NEGATIVE_THRESHOLD:
        return "Negative"
    return "Neutral"


def classify(df: pd.DataFrame, scorer: Scorer | None = None) -> pd.DataFrame:
    """Add ``score`` (-1..1), ``sentiment`` label, ``strength`` (0..1) and ``topics``.

    ``strength`` is the VADER component for the assigned label. It is a *sentiment
    strength* indicator, deliberately not called confidence (it is uncalibrated).
    """
    out = df.copy()
    if out.empty:
        out["score"] = pd.Series(dtype="float64")
        out["sentiment"] = pd.Series(dtype="object")
        out["strength"] = pd.Series(dtype="float64")
        out["topics"] = pd.Series(dtype="object")
        return out
    scorer = scorer or vader_scorer()
    scores: list[dict[str, Any]] = [scorer(t) for t in out["text"]]
    out["score"] = [float(s["compound"]) for s in scores]
    out["sentiment"] = [label_for(s) for s in out["score"]]
    out["strength"] = [
        float(s.get(_COMPONENT[label], 0.0)) for s, label in zip(scores, out["sentiment"], strict=True)
    ]
    return assign_topics(out)
