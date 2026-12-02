"""API contract tests (FastAPI TestClient). Run in CI where fastapi is installed."""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from api.main import create_app  # noqa: E402
from signal_core.cache import TTLCache  # noqa: E402
from signal_core.config import Settings  # noqa: E402
from signal_core.service import FeedbackService  # noqa: E402
from signal_core.storage import Repository  # noqa: E402
from tests.conftest import SAMPLE_CSV, fake_scorer  # noqa: E402


class Provider:
    source = "Google Play"

    def fetch(self, app_id, country, limit):
        return [("slow app crashes", "2026-11-20", 1), ("lovely", "2026-11-21", 5)]


class Discovery:
    def search(self, query, country, limit):
        from signal_core.discovery import SearchOutcome

        return SearchOutcome(results=[{"store": "Google Play", "app_id": "com.a.b", "name": "A", "developer": "D", "rating": 4.0, "icon": "javascript:x", "store_url": ""}], attempted=2, failed=0)


def build(**overrides):
    settings = Settings(env="test", database_url="sqlite:///:memory:", rate_limit_per_minute=overrides.pop("rate", 1000), max_upload_bytes=overrides.pop("max_upload", 50_000), allowed_origins=("http://localhost:3000",))
    service = FeedbackService(settings, Repository(settings.database_url), providers={"Google Play": Provider()}, discovery=Discovery(), scorer=fake_scorer, http=object(), cache=TTLCache(0))
    return TestClient(create_app(settings, service))


@pytest.fixture
def client():
    with build() as test_client:
        yield test_client


def demo_id(client):
    r = client.post("/api/v1/datasets/demo")
    assert r.status_code == 201
    assert r.json()["label"] == "synthetic" and r.json()["app"]["synthetic"] is True
    return r.json()["id"]


def test_health_and_ready_never_leak_secrets(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    body = client.get("/readyz").json()
    assert body["database"] is True and "groq_api_key" not in str(body)


def test_openapi_documents_core_endpoints(client):
    paths = client.get("/openapi.json").json()["paths"]
    for p in ["/api/v1/apps/search", "/api/v1/datasets/collect", "/api/v1/datasets/upload", "/api/v1/datasets/{dataset_id}/analytics", "/api/v1/datasets/{dataset_id}/report.pdf"]:
        assert p in paths


def test_search_sanitises_icons(client):
    r = client.get("/api/v1/apps/search", params={"q": "app", "country": "us"})
    assert r.status_code == 200 and r.json()["results"][0]["icon"] == ""


@pytest.mark.parametrize("params", [{"q": "a"}, {"q": "app", "limit": 99}, {"q": "x" * 300}])
def test_search_validation(client, params):
    assert client.get("/api/v1/apps/search", params=params).status_code == 422


def test_collect_partial_and_validation(client):
    r = client.post("/api/v1/datasets/collect", json={"google_app_id": "com.a.b", "country": "us", "limit": 50, "app": {"name": "A", "icon": "http://evil/x.png"}})
    assert r.status_code == 200 and r.json()["added"] == 2 and r.json()["sources"][0]["origin"] == "live"
    assert client.get(f"/api/v1/datasets/{r.json()['dataset_id']}").json()["app"]["icon"] == ""
    assert client.post("/api/v1/datasets/collect", json={"country": "us", "limit": 50}).status_code == 422
    assert client.post("/api/v1/datasets/collect", json={"apple_app_id": "1", "limit": 50}).status_code == 422


def test_collect_total_failure_returns_502_with_statuses(client):
    r = client.post("/api/v1/datasets/collect", json={"apple_app_id": "12345", "limit": 50})
    assert r.status_code == 502  # this fake service has no Apple provider, so the only source fails
    body = r.json()
    assert body["error"]["code"] == "no_reviews_collected" and body["sources"][0]["status"] == "failed"
    assert body["dataset_id"] is None


def test_upload_flow_and_limits(client):
    r = client.post("/api/v1/datasets/upload", files={"file": ("s.csv", SAMPLE_CSV, "text/csv")})
    assert r.status_code == 201 and r.json()["added"] == 6
    assert client.post("/api/v1/datasets/upload", files={"file": ("s.txt", SAMPLE_CSV, "text/plain")}).status_code == 415
    assert client.post("/api/v1/datasets/upload", files={"file": ("s.csv", b"PK\x03\x04zzzz", "text/csv")}).status_code == 422
    assert client.post("/api/v1/datasets/upload", files={"file": ("s.csv", b"a" * 100_000, "text/csv")}).status_code == 413


def test_unknown_and_malformed_dataset_ids(client):
    assert client.get(f"/api/v1/datasets/{'0' * 32}/analytics").status_code == 404
    assert client.get("/api/v1/datasets/not-an-id/analytics").status_code == 422


def test_analytics_reviews_filters_and_consistency(client):
    did = demo_id(client)
    a = client.get(f"/api/v1/datasets/{did}/analytics").json()
    assert a["provenance"]["includes_synthetic"] and a["total"] == sum(d["count"] for d in a["distribution"])
    neg = client.get(f"/api/v1/datasets/{did}/analytics", params={"sentiments": "Negative"}).json()
    page = client.get(f"/api/v1/datasets/{did}/reviews", params={"sentiments": "Negative", "page_size": 5, "sort": "most_negative"}).json()
    assert page["total"] == neg["total"] and len(page["items"]) == 5 and page["items"][0]["origin"] == "synthetic"
    assert client.get(f"/api/v1/datasets/{did}/reviews", params={"sentiments": "Bad"}).status_code == 422
    assert client.get(f"/api/v1/datasets/{did}/reviews", params={"date_from": "2026-12-01", "date_to": "2026-01-01"}).status_code == 422
    assert client.get(f"/api/v1/datasets/{did}/reviews", params={"page_size": 1000}).status_code == 422


def test_exports(client):
    did = demo_id(client)
    pdf = client.get(f"/api/v1/datasets/{did}/report.pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF") and "attachment" in pdf.headers["content-disposition"]
    csv = client.get(f"/api/v1/datasets/{did}/export.csv", params={"sentiments": "Negative"})
    assert csv.status_code == 200 and csv.headers["content-type"].startswith("text/csv")


def test_summary_without_groq_is_rule_based(client):
    body = client.post(f"/api/v1/datasets/{demo_id(client)}/summary").json()
    assert body["ai_generated"] is False and body["provider"] == "rule-based" and body["verified_facts"]


def test_security_headers_and_cors(client):
    r = client.get("/healthz", headers={"Origin": "http://localhost:3000"})
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    assert "default-src 'none'" in r.headers["content-security-policy"] and r.headers["x-request-id"]
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in client.get("/healthz", headers={"Origin": "https://evil.example"}).headers


def test_rate_limit_returns_429_but_not_for_health():
    with build(rate=3) as c:
        codes = [c.get("/api/v1/apps/search", params={"q": "app"}).status_code for _ in range(5)]
        assert codes[:3] == [200, 200, 200] and codes[3:] == [429, 429]
        assert c.get("/healthz").status_code == 200
        assert "retry-after" in c.get("/api/v1/apps/search", params={"q": "app"}).headers
