import tempfile
import uuid
from pathlib import Path

import pytest

from signal_core.analysis import ReviewFilters
from signal_core.service import FeedbackService
from signal_core.security import ValidationError
from signal_core.storage import DatasetNotFound, Repository
from signal_core.cache import TTLCache


class OkProvider:
    def __init__(self, source="Google Play"):
        self.source, self.calls = source, 0

    def fetch(self, app_id, country, limit):
        self.calls += 1
        return [("slow app crashes", "2026-11-20", 1), ("lovely", "2026-11-21", 5)]


class BoomProvider:
    source = "Apple App Store"

    def fetch(self, *a):
        raise RuntimeError("upstream exploded")


class EmptyProvider:
    source = "Apple App Store"

    def fetch(self, *a):
        return []


_TEST_DB_DIR = Path(tempfile.mkdtemp(prefix="signal-unit-tests-"))


def make(settings, scorer, **providers):
    # File-backed SQLite closes each connection deterministically; this avoids
    # relying on garbage collection for shared in-memory test connections.
    database = _TEST_DB_DIR / f"{uuid.uuid4().hex}.db"
    return FeedbackService(settings, Repository(f"sqlite:///{database}"), providers=providers, scorer=scorer, http=object(), cache=TTLCache(60))


def test_partial_failure_preserves_successes(settings, scorer):
    svc = make(settings, scorer, **{"Google Play": OkProvider(), "Apple App Store": BoomProvider()})
    r = svc.collect(google_app_id="com.a.b", apple_app_id="12345", country="us", limit=50, app={"name": "A"})
    by = {s.source: s for s in r.statuses}
    assert by["Google Play"].status == "ok" and by["Apple App Store"].status == "failed"
    assert r.added == 2 and svc.repo.get_dataset(r.dataset_id)["label"] == "live"


def test_cache_marks_second_fetch_as_cached(settings, scorer):
    prov = OkProvider()
    svc = make(settings, scorer, **{"Google Play": prov})
    first = svc.collect(google_app_id="com.a.b", apple_app_id=None, country="us", limit=50)
    second = svc.collect(google_app_id="com.a.b", apple_app_id=None, country="us", limit=50, dataset_id=first.dataset_id)
    assert prov.calls == 1 and second.statuses[0].origin == "cached" and second.added == 0 and second.total == 2


def test_all_failed_leaves_existing_dataset_untouched(settings, scorer):
    svc = make(settings, scorer, **{"Google Play": OkProvider(), "Apple App Store": BoomProvider()})
    first = svc.collect(google_app_id="com.a.b", apple_app_id=None, country="us", limit=50)
    r = svc.collect(google_app_id=None, apple_app_id="12345", country="us", limit=50, dataset_id=first.dataset_id)
    assert not r.any_success and r.total == 2 and r.dataset_id == first.dataset_id


def test_all_failed_without_dataset_creates_nothing(settings, scorer):
    svc = make(settings, scorer, **{"Apple App Store": EmptyProvider()})
    r = svc.collect(google_app_id=None, apple_app_id="12345", country="us", limit=50)
    assert r.dataset_id is None and r.statuses[0].status == "empty"


@pytest.mark.parametrize("kw", [{"google_app_id": None, "apple_app_id": None}, {"google_app_id": "bad id", "apple_app_id": None}, {"google_app_id": "com.a.b", "apple_app_id": None, "limit": 5}, {"google_app_id": "com.a.b", "apple_app_id": None, "country": "zz"}, {"google_app_id": "com.a.b", "apple_app_id": None, "limit": 99999}])
def test_collect_validates_inputs(settings, scorer, kw):
    svc = make(settings, scorer, **{"Google Play": OkProvider()})
    args = {"country": "us", "limit": 50, **kw}
    with pytest.raises(ValidationError):
        svc.collect(**args)


def test_unknown_dataset(settings, scorer):
    svc = make(settings, scorer, **{"Google Play": OkProvider()})
    with pytest.raises(DatasetNotFound):
        svc.collect(google_app_id="com.a.b", apple_app_id=None, country="us", limit=50, dataset_id="0" * 32)


def test_csv_import_and_merge_dedupes(settings, scorer):
    svc = make(settings, scorer)
    data = b"text,date,rating\nslow and broken,2026-11-01,1\nnice,2026-11-02,5\n"
    did, added, _ = svc.import_csv(data)
    assert added == 2
    _, added2, rep = svc.import_csv(data, dataset_id=did)
    assert added2 == 0 and svc.repo.get_dataset(did)["label"] == "upload"


def test_demo_is_labelled_synthetic_everywhere(settings, scorer):
    svc = make(settings, scorer)
    did = svc.create_demo()
    assert svc.repo.get_dataset(did)["app"]["synthetic"] is True
    a = svc.analytics(did)
    assert a["provenance"]["includes_synthetic"] and set(a["provenance"]["by_origin"]) == {"synthetic"}
    assert a["total"] > 50 and a["issues"] and a["feature_requests"]["count"] > 0


def test_filtered_exports_are_consistent_with_analytics(settings, scorer):
    svc = make(settings, scorer)
    did = svc.create_demo()
    f = ReviewFilters(sentiments=("Negative",))
    n = svc.analytics(did, f)["total"]
    assert svc.csv(did, f).decode("utf-8-sig").count("\n") == n + 1
    assert svc.pdf(did, f).startswith(b"%PDF")


def test_storage_expiry_and_ping(settings, scorer):
    svc = make(settings, scorer)
    did = svc.create_demo()
    assert svc.repo.ping() and svc.repo.delete_expired(30) == 0
    svc.repo._run("UPDATE datasets SET updated_at = '2000-01-01T00:00:00' WHERE id = ?", (did,))
    assert svc.repo.delete_expired(30) == 1
    with pytest.raises(DatasetNotFound):
        svc.repo.get_dataset(did)


def test_sqlite_file_persists(tmp_path):
    url = f"sqlite:///{tmp_path}/sub/x.db"
    did = Repository(url).create_dataset({"name": "n"}, "live")
    assert Repository(url).get_dataset(did)["app"]["name"] == "n"


def test_repository_close_releases_shared_memory_connection():
    repo = Repository("sqlite:///:memory:")
    assert repo._memory_conn is not None
    repo.close()
    assert repo._memory_conn is None
