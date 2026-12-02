"""HTTP access with timeouts and bounded, jittered retries.

``HttpClient`` wraps httpx lazily; services depend only on the tiny ``get_json`` /
``post_json`` interface, so tests substitute fakes or ``httpx.MockTransport``.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from typing import Any, TypeVar

T = TypeVar("T")
USER_AGENT = "SignalFeedbackIntelligence/2.0 (+public store metadata)"


class ProviderError(RuntimeError):
    """A data provider failed in a way retrying will not fix."""


class TransientError(ProviderError):
    """Timeouts, connection resets, 429 and 5xx: worth a bounded retry."""


def with_retries(
    fn: Callable[[], T],
    *,
    retries: int,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
    sleep: Callable[[float], None] = time.sleep,
    jitter: Callable[[], float] = random.random,
) -> T:
    """Call ``fn`` up to ``retries + 1`` times, retrying only :class:`TransientError`."""
    attempt = 0
    while True:
        try:
            return fn()
        except TransientError:
            if attempt >= retries:
                raise
            delay = min(max_delay, base_delay * (2**attempt)) * (0.5 + jitter() / 2)
            sleep(delay)
            attempt += 1


class HttpClient:
    def __init__(self, timeout: float = 15.0, transport: Any = None):
        self.timeout = timeout
        self._transport = transport
        self._client: Any = None

    def _get_client(self) -> Any:
        if self._client is None:
            import httpx

            self._client = httpx.Client(
                timeout=httpx.Timeout(self.timeout),
                headers={"User-Agent": USER_AGENT},
                transport=self._transport,
                follow_redirects=False,
            )
        return self._client

    def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        import httpx

        try:
            response = self._get_client().request(method, url, **kwargs)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            raise TransientError(f"{type(exc).__name__} contacting {httpx.URL(url).host}") from exc
        if response.status_code == 429 or response.status_code >= 500:
            raise TransientError(f"HTTP {response.status_code} from {httpx.URL(url).host}")
        if response.status_code >= 400:
            raise ProviderError(f"HTTP {response.status_code} from {httpx.URL(url).host}")
        try:
            return response.json()
        except ValueError as exc:
            raise ProviderError(f"Invalid JSON from {httpx.URL(url).host}") from exc

    def get_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        return self._request("GET", url, params=params)

    def post_json(self, url: str, payload: dict[str, Any], headers: dict[str, str] | None = None) -> Any:
        return self._request("POST", url, json=payload, headers=headers)

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
