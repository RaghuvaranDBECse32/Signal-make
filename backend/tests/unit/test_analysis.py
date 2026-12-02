from datetime import date

import pandas as pd
import pytest

from signal_core.analysis import (
    ReviewFilters, apply_filters, build_analytics, feature_requests, issues, review_page, trend_summary, trends,
)
from signal_core.analysis_topics import topics_for_text
from signal_core.sentiment import classify, label_for


def test_label_thresholds():
    assert label_for(0.05) == "Positive" and label_for(-0.05) == "Negative" and label_for(0.0) == "Neutral"


def test_classify_adds_columns(sample_df):
    assert {"score", "sentiment", "strength", "topics"} <= set(sample_df.columns)
    assert sample_df.sentiment.value_counts().to_dict() == {"Positive": 3, "Negative": 3}


def test_classify_empty():
    from signal_core.normalize import empty_reviews
    assert classify(empty_reviews(), lambda t: {}).empty


def test_topics_detect_themes_and_feature_requests():
    t = topics_for_text("Please add dark mode. Login is broken and payment failed")
    assert {"Login", "Bugs", "Payments", "Feature request"} <= set(t)


def test_issue_priority_uses_frequency_severity_and_intensity(sample_df):
    ranked = issues(sample_df)
    assert ranked.issue.iloc[0] == "Bugs"  # 2 mentions x 2.5 x 0.8 = 4.0
    assert ranked.priority.iloc[0] == pytest.approx(4.0)
    payments = ranked[ranked.issue == "Payments"].iloc[0]
    assert payments.severity_label == "High" and payments.priority == pytest.approx(2.4)
    assert ranked.priority.is_monotonic_decreasing


def test_issues_ignore_positive_reviews(sample_df):
    assert "Usability" not in issues(sample_df).issue.values


def test_issues_empty():
    assert issues(pd.DataFrame()).empty


def test_filters_combine(sample_df):
    f = ReviewFilters(sources=("CSV",), sentiments=("Negative",), date_from=date(2026, 11, 21), date_to=date(2026, 11, 26), rating_min=1, rating_max=2, query="LOGIN")
    out = apply_filters(sample_df, f)
    assert len(out) == 1 and out.iloc[0].rating == 1


def test_filter_date_bounds_inclusive(sample_df):
    assert len(apply_filters(sample_df, ReviewFilters(date_from=date(2026, 11, 22), date_to=date(2026, 11, 23)))) == 2


def test_missing_ratings_survive_rating_filter(sample_df):
    df = sample_df.copy()
    df["rating"] = None
    assert len(apply_filters(df, ReviewFilters(rating_min=4, rating_max=5))) == len(df)


def test_unknown_source_filter_returns_empty(sample_df):
    assert apply_filters(sample_df, ReviewFilters(sources=("Nope",))).empty


def test_trends_daily(sample_df):
    t = trends(sample_df)
    assert len(t) == 6 and set(t.columns) == {"day", "mean", "count"}


def _series(score_recent, score_prev, per_day=2):
    rows = []
    for i in range(14):
        s = score_recent if i >= 7 else score_prev
        for k in range(per_day):
            rows.append({"date": pd.Timestamp("2026-11-01") + pd.Timedelta(days=i, hours=k), "score": s})
    return pd.DataFrame(rows)


@pytest.mark.parametrize("recent,prev,expected", [(0.5, 0.0, "improving"), (-0.3, 0.2, "declining"), (0.3, 0.28, "stable")])
def test_trend_direction(recent, prev, expected):
    assert trend_summary(_series(recent, prev))["direction"] == expected


def test_trend_needs_enough_data(sample_df):
    assert trend_summary(sample_df)["direction"] == "insufficient_data"


def test_feature_requests_listed():
    df = pd.DataFrame({"text": ["Please add export", "ok"], "date": pd.to_datetime(["2026-01-02", "2026-01-01"]), "source": "CSV", "rating": [4, None], "topics": ["Feature request", ""]})
    fr = feature_requests(df)
    assert fr["count"] == 1 and fr["examples"][0]["rating"] == 4.0


def test_build_analytics_contract(sample_df):
    a = build_analytics(sample_df)
    assert a["total"] == 6 and a["average_rating"] == pytest.approx(2.67, abs=0.01)
    assert sum(d["count"] for d in a["distribution"]) == 6
    assert a["provenance"]["by_origin"] == {"upload": 6} and not a["provenance"]["includes_synthetic"]
    assert "calibrated" in a["sentiment_note"]


def test_build_analytics_empty():
    from signal_core.normalize import empty_reviews
    a = build_analytics(classify(empty_reviews(), lambda t: {}))
    assert a["total"] == 0 and a["average_rating"] is None and a["trend"] == []


def test_review_page_pagination_and_sort(sample_df):
    p = review_page(sample_df, page=2, page_size=4, sort="most_negative")
    assert p["total"] == 6 and p["pages"] == 2 and len(p["items"]) == 2
    assert review_page(sample_df, sort="newest")["items"][0]["date"].startswith("2026-11-25")
    with pytest.raises(ValueError):
        review_page(sample_df, sort="bogus")
