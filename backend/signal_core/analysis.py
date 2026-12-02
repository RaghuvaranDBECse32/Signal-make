"""Business logic shared by the API, reports and dashboards.

Pure pandas; no web-framework imports. All outputs are plain Python / DataFrames so
the same numbers reach Next.js, Streamlit, PDF and CSV.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

import pandas as pd

from .analysis_topics import ISSUE_THEMES, severity_label
from .models import SENTIMENT_NOTE, SENTIMENTS

TOPIC_SEP = ";"


@dataclass(frozen=True)
class ReviewFilters:
    sources: tuple[str, ...] | None = None
    sentiments: tuple[str, ...] | None = None
    date_from: date | None = None
    date_to: date | None = None
    rating_min: int | None = None
    rating_max: int | None = None
    query: str = ""
    extra: dict[str, Any] = field(default_factory=dict, compare=False)


def apply_filters(df: pd.DataFrame, f: ReviewFilters) -> pd.DataFrame:
    """Apply source/sentiment/date/rating/text filters.

    Rows without a rating stay visible even when a rating range is set, because a
    missing rating is not evidence of a low or high one.
    """
    out = df
    if f.sources is not None:
        out = out[out["source"].isin(f.sources)]
    if f.sentiments is not None:
        out = out[out["sentiment"].isin(f.sentiments)]
    days = pd.to_datetime(out["date"], errors="coerce").dt.date
    if f.date_from is not None:
        out = out[days.loc[out.index] >= f.date_from]
        days = days.loc[out.index]
    if f.date_to is not None:
        out = out[days.loc[out.index] <= f.date_to]
    if f.rating_min is not None or f.rating_max is not None:
        low = f.rating_min if f.rating_min is not None else 1
        high = f.rating_max if f.rating_max is not None else 5
        ratings = pd.to_numeric(out["rating"], errors="coerce")
        out = out[ratings.isna() | ratings.between(low, high)]
    query = (f.query or "").strip()
    if query:
        out = out[out["text"].astype(str).str.contains(query, case=False, regex=False, na=False)]
    return out.copy()


def trends(df: pd.DataFrame) -> pd.DataFrame:
    """Daily mean sentiment score and review count."""
    if df.empty:
        return pd.DataFrame({"day": pd.to_datetime([]), "mean": [], "count": []})
    daily = df.assign(day=pd.to_datetime(df["date"]).dt.floor("D")).groupby("day")["score"]
    return daily.agg(["mean", "count"]).reset_index()


def trend_summary(df: pd.DataFrame, *, window_days: int = 7, min_reviews: int = 3) -> dict[str, Any]:
    """Compare the latest window with the one before it.

    Returns ``insufficient_data`` rather than guessing when either window is thin.
    """
    if df.empty:
        return {"direction": "insufficient_data", "delta": None, "recent_mean": None, "previous_mean": None}
    dates = pd.to_datetime(df["date"])
    end = dates.max().normalize() + pd.Timedelta(days=1)
    recent = df[dates >= end - pd.Timedelta(days=window_days)]
    previous = df[(dates >= end - pd.Timedelta(days=2 * window_days)) & (dates < end - pd.Timedelta(days=window_days))]
    if len(recent) < min_reviews or len(previous) < min_reviews:
        return {"direction": "insufficient_data", "delta": None, "recent_mean": None, "previous_mean": None}
    r_mean, p_mean = float(recent["score"].mean()), float(previous["score"].mean())
    delta = r_mean - p_mean
    direction = "improving" if delta >= 0.1 else "declining" if delta <= -0.1 else "stable"
    return {
        "direction": direction,
        "delta": round(delta, 3),
        "recent_mean": round(r_mean, 3),
        "previous_mean": round(p_mean, 3),
    }


def issues(df: pd.DataFrame) -> pd.DataFrame:
    """Rank recurring complaint themes among negative reviews.

    priority = severity weight x sum of negative sentiment intensity, so it grows with
    frequency, severity and how negative the wording is. It is a triage aid, not proof.
    """
    columns = ["issue", "frequency", "severity", "severity_label", "avg_intensity", "share_of_negative", "priority"]
    if df.empty or "topics" not in df:
        return pd.DataFrame(columns=columns)
    negative = df[df["sentiment"].eq("Negative")]
    rows = []
    for name, theme in ISSUE_THEMES.items():
        mask = negative["topics"].astype(str).str.split(TOPIC_SEP).apply(lambda items, n=name: n in items)
        subset = negative[mask]
        if subset.empty:
            continue
        weight = float(theme["severity"])  # type: ignore[arg-type]
        intensity = float((-subset["score"]).sum())
        rows.append(
            {
                "issue": name,
                "frequency": int(len(subset)),
                "severity": weight,
                "severity_label": severity_label(weight),
                "avg_intensity": round(intensity / len(subset), 3),
                "share_of_negative": round(len(subset) / len(negative), 3),
                "priority": round(weight * intensity, 2),
            }
        )
    if not rows:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(rows, columns=columns).sort_values(["priority", "frequency"], ascending=False, ignore_index=True)


def feature_requests(df: pd.DataFrame, limit: int = 10) -> dict[str, Any]:
    if df.empty or "topics" not in df:
        return {"count": 0, "examples": []}
    mask = df["topics"].astype(str).str.split(TOPIC_SEP).apply(lambda items: "Feature request" in items)
    subset = df[mask].sort_values("date", ascending=False)
    examples = [
        {
            "text": str(r.text)[:240],
            "date": pd.Timestamp(r.date).strftime("%Y-%m-%d"),
            "source": r.source,
            "rating": None if pd.isna(r.rating) else float(r.rating),
        }
        for r in subset.head(limit).itertuples()
    ]
    return {"count": int(len(subset)), "examples": examples}


def distribution(df: pd.DataFrame) -> list[dict[str, Any]]:
    total = len(df)
    counts = df["sentiment"].value_counts() if total else pd.Series(dtype=int)
    return [
        {"sentiment": s, "count": int(counts.get(s, 0)), "share": round(int(counts.get(s, 0)) / total, 4) if total else 0.0}
        for s in SENTIMENTS
    ]


def provenance(df: pd.DataFrame) -> dict[str, Any]:
    by_origin = df["origin"].value_counts().to_dict() if len(df) else {}
    by_source = df["source"].value_counts().to_dict() if len(df) else {}
    return {
        "by_origin": {k: int(v) for k, v in by_origin.items()},
        "by_source": {k: int(v) for k, v in by_source.items()},
        "includes_synthetic": bool(by_origin.get("synthetic", 0)),
    }


def build_analytics(df: pd.DataFrame) -> dict[str, Any]:
    """Single source of truth for every analytics view (Next.js, Streamlit, PDF)."""
    total = len(df)
    ratings = pd.to_numeric(df["rating"], errors="coerce") if total else pd.Series(dtype=float)
    avg = ratings.mean() if total and ratings.notna().any() else None
    daily = trends(df)
    trend_rows = [
        {"date": pd.Timestamp(r.day).strftime("%Y-%m-%d"), "mean": round(float(r.mean), 4), "count": int(r.count)}
        for r in daily.itertuples()
    ]
    issue_df = issues(df)
    first = pd.to_datetime(df["date"]).min() if total else None
    last = pd.to_datetime(df["date"]).max() if total else None
    return {
        "total": int(total),
        "average_rating": None if avg is None else round(float(avg), 2),
        "rated_reviews": int(ratings.notna().sum()) if total else 0,
        "date_range": {
            "start": None if first is None else first.strftime("%Y-%m-%d"),
            "end": None if last is None else last.strftime("%Y-%m-%d"),
        },
        "distribution": distribution(df),
        "trend": trend_rows,
        "trend_summary": trend_summary(df),
        "issues": issue_df.to_dict(orient="records"),
        "feature_requests": feature_requests(df),
        "provenance": provenance(df),
        "sentiment_note": SENTIMENT_NOTE,
    }


SORTS = ("newest", "oldest", "most_negative", "most_positive")


def review_page(df: pd.DataFrame, *, page: int = 1, page_size: int = 25, sort: str = "newest") -> dict[str, Any]:
    """Sorted, paginated review list in API shape (topics split into a list)."""
    if sort not in SORTS:
        raise ValueError(f"sort must be one of {', '.join(SORTS)}")
    ordering = {
        "newest": ("date", False),
        "oldest": ("date", True),
        "most_negative": ("score", True),
        "most_positive": ("score", False),
    }[sort]
    ordered = df.sort_values([ordering[0], "review_id"], ascending=[ordering[1], True]) if len(df) else df
    total = len(ordered)
    pages = max(1, -(-total // page_size))
    chunk = ordered.iloc[(page - 1) * page_size : page * page_size]
    items = [
        {
            "review_id": r.review_id,
            "text": r.text,
            "date": pd.Timestamp(r.date).strftime("%Y-%m-%d %H:%M"),
            "rating": None if pd.isna(r.rating) else float(r.rating),
            "source": r.source,
            "origin": r.origin,
            "score": round(float(r.score), 4),
            "sentiment": r.sentiment,
            "strength": round(float(r.strength), 4),
            "topics": [t for t in str(r.topics).split(TOPIC_SEP) if t],
        }
        for r in chunk.itertuples()
    ]
    return {"items": items, "total": int(total), "page": page, "page_size": page_size, "pages": pages}
