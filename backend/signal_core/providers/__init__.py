"""Review providers. Each returns raw ``(text, date, rating)`` tuples."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
from typing import Any, Protocol

from ..http import TransientError


class ReviewProvider(Protocol):
    source: str

    def fetch(self, app_id: str, country: str, limit: int) -> list[tuple[Any, Any, Any]]: ...


def run_with_timeout(fn: Any, timeout: float) -> Any:
    """Run a blocking call (e.g. the google-play-scraper) with a hard wall-clock limit."""
    pool = ThreadPoolExecutor(max_workers=1)
    future = pool.submit(fn)
    try:
        return future.result(timeout=timeout)
    except FuturesTimeout as exc:
        raise TransientError(f"Provider call exceeded {timeout:.0f}s") from exc
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
