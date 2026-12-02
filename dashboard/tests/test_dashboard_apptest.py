"""Streamlit AppTest suite with a fake API (no network, no backend needed)."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).parent.parent / "app.py")
DID = "a" * 32


def analytics(total=10, synthetic=True):
    return {
        "total": total, "average_rating": 3.5, "rated_reviews": total,
        "date_range": {"start": "2026-11-01", "end": "2026-11-20"},
        "distribution": [{"sentiment": "Positive", "count": 5, "share": 0.5}, {"sentiment": "Neutral", "count": 2, "share": 0.2}, {"sentiment": "Negative", "count": 3, "share": 0.3}],
        "trend": [{"date": "2026-11-01", "mean": 0.2, "count": 4}, {"date": "2026-11-02", "mean": -0.1, "count": 6}],
        "trend_summary": {"direction": "stable", "delta": 0.0, "recent_mean": 0.1, "previous_mean": 0.1},
        "issues": [{"issue": "Bugs", "frequency": 3, "severity": 2.5, "severity_label": "Medium", "avg_intensity": 0.8, "share_of_negative": 1.0, "priority": 6.0}],
        "feature_requests": {"count": 1, "examples": [{"text": "Please add dark mode", "date": "2026-11-02", "source": "Synthetic demo", "rating": 4.0}]},
        "provenance": {"by_origin": {"synthetic": total} if synthetic else {"live": total}, "by_source": {"Synthetic demo": total}, "includes_synthetic": synthetic},
        "sentiment_note": "n",
    }


class FakeApi:
    def __init__(self, total=10, fail=False):
        self.total, self.fail = total, fail

    def demo(self):
        return {"id": DID, "label": "synthetic", "app": {"name": "Synthetic demo app"}}

    def dataset(self, dataset_id):
        return {"id": dataset_id, "app": {"name": "Synthetic demo app"}}

    def analytics(self, dataset_id, params):
        from api_client import ApiError

        if self.fail:
            raise ApiError("Cannot reach the Signal API")
        return analytics(self.total if params else 10)

    def reviews(self, *a):
        return {"items": [{"review_id": "r", "text": "slow", "date": "2026-11-02 10:00", "rating": 1.0, "source": "Synthetic demo", "origin": "synthetic", "score": -0.8, "sentiment": "Negative", "strength": 0.8, "topics": ["Performance"]}], "total": 1, "page": 1, "pages": 1}

    def summary(self, *a):
        return {"ai_generated": False, "headline": "10 reviews analysed", "recommendations": ["Investigate Bugs"], "verified_facts": {"total_reviews": 10}, "disclaimer": "d", "warning": None}

    def pdf(self, *a):
        return b"%PDF-1.4"

    def csv(self, *a):
        return b"date\n"


def make(api):
    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["_api_override"] = api
    at.session_state["dataset_id"] = DID
    return at.run()


def test_renders_overview_with_synthetic_warning_and_kpis():
    at = make(FakeApi())
    assert not at.exception
    assert any("SYNTHETIC" in w.value for w in at.warning)
    assert {m.label for m in at.metric} >= {"Reviews collected", "Duplicates removed", "Invalid upload rows dropped"}
    assert "10" in {m.value for m in at.metric}


def test_empty_state_without_dataset():
    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["_api_override"] = FakeApi()
    at.run()
    assert not at.exception and any("Load demo data" in i.value for i in at.info)


def test_api_failure_shows_readable_error():
    at = make(FakeApi(fail=True))
    assert not at.exception and any("Cannot reach" in e.value for e in at.error)


def test_filters_with_no_matches_show_empty_state():
    at = make(FakeApi(total=0))
    at.sidebar.text_input[0].set_value("zzz").run()
    assert any("No reviews match" in i.value for i in at.info)


def test_load_demo_button_sets_dataset():
    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["_api_override"] = FakeApi()
    at.run()
    next(b for b in at.button if b.label.startswith("Load synthetic")).click().run()
    assert at.session_state["dataset_id"] == DID and not at.exception
