"""Application discovery: name search, store-URL parsing and identifier resolution."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qs, urlparse

from .http import ProviderError, TransientError, with_retries
from .models import SOURCE_APPLE, SOURCE_GOOGLE
from .providers import run_with_timeout
from .security import safe_icon_url, validate_apple_id, validate_country, validate_google_id

ITUNES_SEARCH = "https://itunes.apple.com/search"
ITUNES_LOOKUP = "https://itunes.apple.com/lookup"


@dataclass
class SearchOutcome:
    results: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    attempted: int = 0
    failed: int = 0

    @property
    def all_failed(self) -> bool:
        return self.attempted > 0 and self.failed == self.attempted


def parse_store_url(value: str) -> dict[str, str] | None:
    """Return ``{store, app_id}`` for a Google Play / App Store URL, else ``None``."""
    value = str(value or "").strip()
    if not value or " " in value:
        return None
    candidate = value if "://" in value else f"https://{value}"
    try:
        parsed = urlparse(candidate)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return None
    if host == "play.google.com":
        app_id = parse_qs(parsed.query).get("id", [None])[0]
        if app_id:
            try:
                return {"store": SOURCE_GOOGLE, "app_id": validate_google_id(app_id)}
            except ValueError:
                return None
        return None
    if host in {"apps.apple.com", "itunes.apple.com"}:
        for segment in reversed([s for s in parsed.path.split("/") if s]):
            if segment.startswith("id") and segment[2:].isdigit():
                return {"store": SOURCE_APPLE, "app_id": segment[2:]}
        return None
    return None


def resolve_identifier(value: str) -> dict[str, str] | None:
    """Resolve a URL *or* a bare Play package ID / numeric Apple ID automatically."""
    from_url = parse_store_url(value)
    if from_url:
        return from_url
    text = str(value or "").strip()
    try:
        return {"store": SOURCE_APPLE, "app_id": validate_apple_id(text)}
    except ValueError:
        pass
    if "." in text:
        try:
            return {"store": SOURCE_GOOGLE, "app_id": validate_google_id(text)}
        except ValueError:
            return None
    return None


def _google_result(item: dict[str, Any]) -> dict[str, Any]:
    app_id = str(item.get("appId", ""))
    return {
        "store": SOURCE_GOOGLE,
        "app_id": app_id,
        "name": str(item.get("title") or ""),
        "developer": str(item.get("developer") or ""),
        "rating": item.get("score"),
        "icon": safe_icon_url(item.get("icon")),
        "store_url": f"https://play.google.com/store/apps/details?id={app_id}" if app_id else "",
    }


def _apple_result(item: dict[str, Any]) -> dict[str, Any]:
    app_id = str(item.get("trackId", ""))
    return {
        "store": SOURCE_APPLE,
        "app_id": app_id,
        "name": str(item.get("trackName") or ""),
        "developer": str(item.get("sellerName") or ""),
        "rating": item.get("averageUserRating"),
        "icon": safe_icon_url(item.get("artworkUrl512") or item.get("artworkUrl100")),
        "store_url": str(item.get("trackViewUrl") or "") if str(item.get("trackViewUrl") or "").startswith("https://apps.apple.com/") else "",
    }


def _default_play_fns() -> tuple[Callable[..., Any], Callable[..., Any]]:
    from google_play_scraper import app as play_app
    from google_play_scraper import search as play_search

    return play_search, play_app


class AppDiscovery:
    def __init__(
        self,
        http: Any,
        *,
        timeout: float = 15.0,
        retries: int = 2,
        play_search: Callable[..., Any] | None = None,
        play_app: Callable[..., Any] | None = None,
        sleep: Callable[[float], None] | None = None,
    ):
        self.http = http
        self.timeout = timeout
        self.retries = retries
        self._play_search = play_search
        self._play_app = play_app
        self._retry_kwargs: dict[str, Any] = {"retries": retries}
        if sleep:
            self._retry_kwargs["sleep"] = sleep

    def _play(self) -> tuple[Callable[..., Any], Callable[..., Any]]:
        if self._play_search and self._play_app:
            return self._play_search, self._play_app
        return _default_play_fns()

    def _apple(self, params: dict[str, Any], url: str) -> list[dict[str, Any]]:
        payload = with_retries(lambda: self.http.get_json(url, params=params), **self._retry_kwargs)
        items = payload.get("results", []) if isinstance(payload, dict) else []
        return [_apple_result(i) for i in items if i.get("trackId")]

    def search(self, query: str, country: str = "us", limit: int = 8) -> SearchOutcome:
        query = str(query or "").strip()
        if len(query) < 2:
            raise ValueError("Enter at least two characters or paste a store URL")
        if len(query) > 200:
            raise ValueError("Search text is too long")
        country = validate_country(country)
        limit = max(1, min(int(limit), 15))
        outcome = SearchOutcome()
        resolved = resolve_identifier(query)
        if resolved:
            outcome = self._lookup(resolved, country, outcome)
            # A bare token such as "spotify.com" may merely look like an ID: fall back to name search.
            if outcome.results or parse_store_url(query):
                return outcome
            outcome = SearchOutcome()

        outcome.attempted = 2
        try:
            play_search, _ = self._play()
            items = with_retries(
                lambda: run_with_timeout(lambda: play_search(query, lang="en", country=country, n_hits=limit), self.timeout),
                **self._retry_kwargs,
            )
            outcome.results.extend(r for r in map(_google_result, items) if r["app_id"])
        except Exception as exc:  # unofficial scraper: any failure is a provider failure
            outcome.failed += 1
            outcome.warnings.append(f"Google Play search unavailable ({type(exc).__name__}).")
        try:
            outcome.results.extend(self._apple({"term": query, "country": country, "entity": "software", "limit": limit}, ITUNES_SEARCH))
        except (ProviderError, TransientError) as exc:
            outcome.failed += 1
            outcome.warnings.append(f"Apple App Store search unavailable ({exc}).")
        outcome.results = list({(r["store"], r["app_id"]): r for r in outcome.results}.values())
        return outcome

    def _lookup(self, resolved: dict[str, str], country: str, outcome: SearchOutcome) -> SearchOutcome:
        outcome.attempted = 1
        try:
            if resolved["store"] == SOURCE_GOOGLE:
                _, play_app = self._play()
                item = with_retries(
                    lambda: run_with_timeout(lambda: play_app(resolved["app_id"], lang="en", country=country), self.timeout),
                    **self._retry_kwargs,
                )
                if item:
                    outcome.results.append(_google_result(item))
            else:
                outcome.results.extend(self._apple({"id": resolved["app_id"], "country": country}, ITUNES_LOOKUP))
        except Exception as exc:
            outcome.failed += 1
            outcome.warnings.append(f"{resolved['store']} lookup unavailable ({type(exc).__name__}).")
        return outcome


