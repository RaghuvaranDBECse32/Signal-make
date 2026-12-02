"""Thin HTTP client for the Signal API. The dashboard contains no business logic."""

from __future__ import annotations

import os
from datetime import date
from typing import Any

import httpx

DEFAULT_API_URL = "http://localhost:8000"


class ApiError(RuntimeError):
    """Readable API failure (message is safe to show to users)."""


def base_url() -> str:
    return os.environ.get("SIGNAL_API_URL", DEFAULT_API_URL).rstrip("/")


def filter_params(
    sources: list[str] | None = None,
    sentiments: list[str] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    rating: tuple[int, int] | None = None,
    query: str = "",
) -> dict[str, Any]:
    params: dict[str, Any] = {}
    if sources:
        params["sources"] = sources
    if sentiments:
        params["sentiments"] = sentiments
    if date_from:
        params["date_from"] = date_from.isoformat()
    if date_to:
        params["date_to"] = date_to.isoformat()
    if rating and rating != (1, 5):
        params["rating_min"], params["rating_max"] = rating
    if query.strip():
        params["q"] = query.strip()
    return params


class SignalApi:
    def __init__(self, url: str | None = None, timeout: float = 60.0, transport: Any = None):
        self.url = (url or base_url()).rstrip("/")
        self._client = httpx.Client(timeout=timeout, transport=transport)

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            response = self._client.request(method, f"{self.url}{path}", **kwargs)
        except httpx.HTTPError as exc:
            raise ApiError(f"Cannot reach the Signal API at {self.url} ({type(exc).__name__}). Is the backend running?") from exc
        if response.status_code >= 400:
            try:
                message = response.json()["error"]["message"]
            except (ValueError, KeyError, TypeError):
                message = f"HTTP {response.status_code}"
            raise ApiError(message)
        return response

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/readyz").json()  # type: ignore[no-any-return]

    def search(self, q: str, country: str) -> dict[str, Any]:
        return self._request("GET", "/api/v1/apps/search", params={"q": q, "country": country}).json()  # type: ignore[no-any-return]

    def collect(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return self._request("POST", "/api/v1/datasets/collect", json=payload).json()  # type: ignore[no-any-return]
        except ApiError:
            raise

    def demo(self) -> dict[str, Any]:
        return self._request("POST", "/api/v1/datasets/demo").json()  # type: ignore[no-any-return]

    def upload(self, filename: str, data: bytes, dataset_id: str | None = None) -> dict[str, Any]:
        form = {"dataset_id": dataset_id} if dataset_id else {}
        return self._request("POST", "/api/v1/datasets/upload", files={"file": (filename, data, "text/csv")}, data=form).json()  # type: ignore[no-any-return]

    def dataset(self, dataset_id: str) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/datasets/{dataset_id}").json()  # type: ignore[no-any-return]

    def analytics(self, dataset_id: str, params: dict[str, Any]) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/datasets/{dataset_id}/analytics", params=params).json()  # type: ignore[no-any-return]

    def reviews(self, dataset_id: str, params: dict[str, Any], page: int, sort: str) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/datasets/{dataset_id}/reviews", params={**params, "page": page, "page_size": 25, "sort": sort}).json()  # type: ignore[no-any-return]

    def summary(self, dataset_id: str, params: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/datasets/{dataset_id}/summary", params=params).json()  # type: ignore[no-any-return]

    def pdf(self, dataset_id: str, params: dict[str, Any]) -> bytes:
        return self._request("GET", f"/api/v1/datasets/{dataset_id}/report.pdf", params=params).content

    def csv(self, dataset_id: str, params: dict[str, Any]) -> bytes:
        return self._request("GET", f"/api/v1/datasets/{dataset_id}/export.csv", params=params).content
