"""Google Play reviews via the unofficial ``google-play-scraper`` (paginated, bounded)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..http import ProviderError, TransientError, with_retries
from ..models import SOURCE_GOOGLE
from ..security import validate_country, validate_google_id
from . import run_with_timeout

BATCH = 200
# (app_id, country, count, continuation_token) -> (rows, next_token)
ReviewsFn = Callable[[str, str, int, Any], tuple[list[dict[str, Any]], Any]]


def _default_reviews_fn() -> ReviewsFn:
    from google_play_scraper import Sort, reviews

    def call(app_id: str, country: str, count: int, token: Any) -> tuple[list[dict[str, Any]], Any]:
        return reviews(app_id, lang="en", country=country, sort=Sort.NEWEST, count=count, continuation_token=token)

    return call


class GooglePlayProvider:
    source = SOURCE_GOOGLE

    def __init__(
        self,
        *,
        timeout: float = 15.0,
        retries: int = 2,
        reviews_fn: ReviewsFn | None = None,
        sleep: Callable[[float], None] | None = None,
    ):
        self.timeout = timeout
        self.retries = retries
        self._reviews_fn = reviews_fn
        self._sleep = sleep

    def fetch(self, app_id: str, country: str, limit: int) -> list[tuple[Any, Any, Any]]:
        app_id = validate_google_id(app_id)
        country = validate_country(country)
        fn = self._reviews_fn or _default_reviews_fn()
        rows: list[tuple[Any, Any, Any]] = []
        token: Any = None
        max_pages = (limit // BATCH) + 3  # hard bound even if the scraper misbehaves
        for _ in range(max_pages):
            want = min(BATCH, limit - len(rows))
            if want <= 0:
                break

            def call(want: int = want, token: Any = token) -> tuple[list[dict[str, Any]], Any]:
                return run_with_timeout(lambda: fn(app_id, country, want, token), self.timeout)  # type: ignore[no-any-return]

            kwargs: dict[str, Any] = {"retries": self.retries}
            if self._sleep:
                kwargs["sleep"] = self._sleep
            try:
                batch, token = with_retries(call, **kwargs)
            except TransientError:
                raise
            except Exception as exc:  # scraper raises assorted exceptions on blocks/changes
                raise ProviderError(f"Google Play request failed: {type(exc).__name__}") from exc
            rows.extend((r.get("content"), r.get("at"), r.get("score")) for r in batch)
            if not batch or token is None:
                break
        return rows[:limit]
