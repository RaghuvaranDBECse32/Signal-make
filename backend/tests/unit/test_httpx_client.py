"""HttpClient behaviour against httpx.MockTransport (skipped where httpx is not installed)."""

import pytest

httpx = pytest.importorskip("httpx")

from signal_core.http import HttpClient, ProviderError, TransientError  # noqa: E402


def client(handler):
    return HttpClient(timeout=1, transport=httpx.MockTransport(handler))


def test_get_json_ok():
    c = client(lambda r: httpx.Response(200, json={"a": 1}))
    assert c.get_json("https://itunes.apple.com/search", {"term": "x"}) == {"a": 1}


@pytest.mark.parametrize("status", [429, 500, 503])
def test_retryable_statuses_raise_transient(status):
    with pytest.raises(TransientError):
        client(lambda r: httpx.Response(status)).get_json("https://x.test/")


def test_client_errors_are_permanent():
    with pytest.raises(ProviderError) as exc:
        client(lambda r: httpx.Response(404)).get_json("https://x.test/")
    assert not isinstance(exc.value, TransientError)


def test_timeouts_and_network_errors_are_transient():
    def boom(request):
        raise httpx.ConnectTimeout("t")

    with pytest.raises(TransientError):
        client(boom).get_json("https://x.test/")


def test_invalid_json_is_permanent():
    with pytest.raises(ProviderError):
        client(lambda r: httpx.Response(200, text="<html>")).get_json("https://x.test/")


def test_post_json_sends_payload():
    seen = {}

    def handler(request):
        seen["body"] = request.content
        return httpx.Response(200, json={"ok": True})

    assert client(handler).post_json("https://x.test/", {"a": 1}, {"X": "y"}) == {"ok": True}
    assert b'"a"' in seen["body"]
