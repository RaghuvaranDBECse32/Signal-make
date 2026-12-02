import pytest

from signal_core.cache import TTLCache
from signal_core.http import ProviderError, TransientError, with_retries
from signal_core.ratelimit import SlidingWindowLimiter


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


def test_cache_expiry_and_eviction():
    c = Clock()
    cache = TTLCache(10, max_entries=2, clock=c)
    cache.set("a", 1)
    c.t = 1
    cache.set("b", 2)
    c.t = 2
    cache.set("c", 3)
    assert cache.get("a") is None and cache.get("b") == 2 and len(cache) == 2
    c.t = 100
    assert cache.get("b") is None


def test_cache_disabled_with_zero_ttl():
    cache = TTLCache(0)
    cache.set("a", 1)
    assert cache.get("a") is None


def test_rate_limiter_window():
    c = Clock()
    lim = SlidingWindowLimiter(2, 60, clock=c)
    assert lim.check("ip")[0] and lim.check("ip")[0]
    ok, retry = lim.check("ip")
    assert not ok and retry == pytest.approx(60)
    assert lim.check("other")[0]
    c.t = 61
    assert lim.check("ip")[0]


def test_retry_is_bounded_and_backs_off():
    calls, sleeps = [], []

    def fn():
        calls.append(1)
        raise TransientError("x")

    with pytest.raises(TransientError):
        with_retries(fn, retries=2, sleep=sleeps.append, jitter=lambda: 1.0)
    assert len(calls) == 3 and sleeps == [0.5, 1.0]


def test_retry_recovers_and_skips_permanent_errors():
    state = {"n": 0}

    def flaky():
        state["n"] += 1
        if state["n"] < 2:
            raise TransientError("x")
        return "ok"

    assert with_retries(flaky, retries=3, sleep=lambda s: None) == "ok"

    def perm():
        raise ProviderError("no")

    with pytest.raises(ProviderError):
        with_retries(perm, retries=3, sleep=lambda s: None)
