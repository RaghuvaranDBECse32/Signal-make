"""Apple App Store customer reviews via the public RSS JSON feed (max 10 pages)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..http import TransientError, with_retries
from ..models import SOURCE_APPLE
from ..security import validate_apple_id, validate_country

MAX_PAGES = 10  # Apple exposes at most 10 pages of ~50 reviews.
FEED = "https://itunes.apple.com/{country}/rss/customerreviews/page={page}/id={app_id}/sortby=mostrecent/json"


def _label(node: Any) -> Any:
    return node.get("label") if isinstance(node, dict) else None


class AppleProvider:
    source = SOURCE_APPLE

    def __init__(self, http: Any, *, retries: int = 2, sleep: Callable[[float], None] | None = None):
        self.http = http
        self.retries = retries
        self._sleep = sleep

    def fetch(self, app_id: str, country: str, limit: int) -> list[tuple[Any, Any, Any]]:
        app_id = validate_apple_id(app_id)
        country = validate_country(country)
        rows: list[tuple[Any, Any, Any]] = []
        kwargs: dict[str, Any] = {"retries": self.retries}
        if self._sleep:
            kwargs["sleep"] = self._sleep
        for page in range(1, MAX_PAGES + 1):
            url = FEED.format(country=country, page=page, app_id=app_id)
            try:
                payload = with_retries(lambda url=url: self.http.get_json(url), **kwargs)
            except TransientError:
                if rows:  # keep what we already have rather than failing the whole source
                    break
                raise
            entries = payload.get("feed", {}).get("entry", []) if isinstance(payload, dict) else []
            if isinstance(entries, dict):  # single-entry feeds are returned as an object
                entries = [entries]
            reviews = [e for e in entries if isinstance(e, dict) and "im:rating" in e]
            if not reviews:
                break
            rows.extend((_label(e.get("content")), _label(e.get("updated")), _label(e.get("im:rating"))) for e in reviews)
            if len(rows) >= limit:
                break
        return rows[:limit]
