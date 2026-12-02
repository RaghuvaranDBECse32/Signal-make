import datetime as dt

import pytest

from signal_core.discovery import AppDiscovery, parse_store_url, resolve_identifier
from signal_core.http import ProviderError, TransientError
from signal_core.providers.apple import AppleProvider
from signal_core.providers.google_play import GooglePlayProvider
from signal_core.security import ValidationError

NOSLEEP = {"sleep": lambda s: None}


class FakeHttp:
    def __init__(self, handler):
        self.handler, self.calls = handler, []

    def get_json(self, url, params=None):
        self.calls.append((url, params))
        return self.handler(url, params)


def apple_entry(i):
    return {"content": {"label": f"review {i}"}, "updated": {"label": "2026-11-01T10:00:00-07:00"}, "im:rating": {"label": "4"}}


def test_google_pagination_stops_at_limit_and_bounds_requests():
    seen = []

    def fn(app_id, country, count, token):
        seen.append((count, token))
        return [{"content": f"r{len(seen)}-{i}", "at": dt.datetime(2026, 11, 1), "score": 5} for i in range(count)], "next"

    rows = GooglePlayProvider(reviews_fn=fn, **NOSLEEP).fetch("com.a.b", "us", 450)
    assert len(rows) == 450 and [c for c, _ in seen] == [200, 200, 50]
    assert seen[1][1] == "next"


def test_google_stops_when_no_token():
    rows = GooglePlayProvider(reviews_fn=lambda *a: ([{"content": "x", "at": 1, "score": 1}], None), **NOSLEEP).fetch("com.a.b", "us", 100)
    assert len(rows) == 1


def test_google_retries_transient_then_succeeds():
    n = {"c": 0}

    def fn(*a):
        n["c"] += 1
        if n["c"] == 1:
            raise TransientError("blip")
        return [{"content": "x", "at": 1, "score": 1}], None

    assert len(GooglePlayProvider(reviews_fn=fn, retries=2, **NOSLEEP).fetch("com.a.b", "us", 20)) == 1


def test_google_wraps_unexpected_errors():
    def fn(*a):
        raise KeyError("scraper changed")

    with pytest.raises(ProviderError):
        GooglePlayProvider(reviews_fn=fn, **NOSLEEP).fetch("com.a.b", "us", 20)


def test_google_timeout_is_transient():
    import time

    p = GooglePlayProvider(reviews_fn=lambda *a: time.sleep(1.5), timeout=0.05, retries=0, **NOSLEEP)
    with pytest.raises(TransientError):
        p.fetch("com.a.b", "us", 20)


def test_google_rejects_bad_ids():
    with pytest.raises(ValidationError):
        GooglePlayProvider(reviews_fn=lambda *a: ([], None)).fetch("../x", "us", 20)


def test_apple_paginates_and_skips_app_metadata_entry():
    def handler(url, params):
        page = int(url.split("page=")[1].split("/")[0])
        return {"feed": {"entry": [{"im:name": {"label": "App"}}] + [apple_entry(f"{page}-{i}") for i in range(3)]}} if page <= 2 else {"feed": {}}

    http = FakeHttp(handler)
    rows = AppleProvider(http, **NOSLEEP).fetch("324684580", "us", 100)
    assert len(rows) == 6 and len(http.calls) == 3


def test_apple_keeps_partial_rows_when_later_page_fails():
    def handler(url, params):
        if "page=1/" in url:
            return {"feed": {"entry": [apple_entry(1)]}}
        raise TransientError("503")

    assert len(AppleProvider(FakeHttp(handler), retries=1, **NOSLEEP).fetch("324684580", "us", 100)) == 1


def test_apple_first_page_failure_propagates():
    def handler(url, params):
        raise TransientError("503")

    with pytest.raises(TransientError):
        AppleProvider(FakeHttp(handler), retries=1, **NOSLEEP).fetch("324684580", "us", 100)


def test_apple_single_entry_object_form():
    rows = AppleProvider(FakeHttp(lambda u, p: {"feed": {"entry": apple_entry(1)}} if "page=1/" in u else {}), **NOSLEEP).fetch("324684580", "us", 10)
    assert len(rows) == 1


@pytest.mark.parametrize(
    "value,expected",
    [
        ("https://play.google.com/store/apps/details?id=com.spotify.music", ("Google Play", "com.spotify.music")),
        ("https://apps.apple.com/in/app/spotify/id324684580", ("Apple App Store", "324684580")),
        ("apps.apple.com/us/app/x/id1", ("Apple App Store", "1")),
        ("https://example.com/?id=com.a.b", None),
        ("https://play.google.com/store/apps/details", None),
        ("two words", None),
    ],
)
def test_parse_store_url(value, expected):
    got = parse_store_url(value)
    assert (None if got is None else (got["store"], got["app_id"])) == expected


def test_resolve_bare_ids():
    assert resolve_identifier("324684580")["store"] == "Apple App Store"
    assert resolve_identifier("com.spotify.music")["store"] == "Google Play"
    assert resolve_identifier("Spotify") is None


PLAY_ITEM = {"appId": "com.x.y", "title": "X", "developer": "Dev", "score": 4.1, "icon": "https://play-lh.googleusercontent.com/i"}
APPLE_ITEM = {"trackId": 99, "trackName": "X", "sellerName": "Dev", "averageUserRating": 4.5, "artworkUrl100": "https://is1-ssl.mzstatic.com/a.png", "trackViewUrl": "https://apps.apple.com/us/app/x/id99"}


def discovery(play_search=None, play_app=None, handler=None):
    return AppDiscovery(FakeHttp(handler or (lambda u, p: {"results": [APPLE_ITEM]})), play_search=play_search or (lambda *a, **k: [PLAY_ITEM]), play_app=play_app or (lambda *a, **k: PLAY_ITEM), **NOSLEEP)


def test_search_merges_both_stores_with_safe_icons():
    out = discovery().search("xy", "us")
    assert {r["store"] for r in out.results} == {"Google Play", "Apple App Store"} and not out.warnings
    assert all(r["icon"].startswith("https://") for r in out.results)


def test_search_keeps_apple_results_when_google_fails():
    def boom(*a, **k):
        raise RuntimeError("blocked")

    out = discovery(play_search=boom).search("spotify", "us")
    assert len(out.results) == 1 and out.warnings and not out.all_failed


def test_search_all_failed_flag():
    def boom(*a, **k):
        raise RuntimeError("blocked")

    def apple_down(u, p):
        raise ProviderError("down")

    out = discovery(play_search=boom, handler=apple_down).search("spotify", "us")
    assert out.all_failed and not out.results


def test_search_malicious_icon_dropped():
    bad = dict(PLAY_ITEM, icon="javascript:alert(1)")
    out = discovery(play_search=lambda *a, **k: [bad]).search("xy", "us")
    assert [r["icon"] for r in out.results if r["store"] == "Google Play"] == [""]


def test_url_lookup_uses_exact_id():
    out = discovery().search("https://apps.apple.com/us/app/x/id99", "us")
    assert len(out.results) == 1 and out.results[0]["app_id"] == "99"


def test_bare_domain_like_query_falls_back_to_name_search():
    def none_app(*a, **k):
        raise RuntimeError("no such app")

    out = discovery(play_app=none_app).search("spotify.com", "us")
    assert out.results  # name search ran after the failed ID lookup


def test_search_validates_input():
    with pytest.raises(ValueError):
        discovery().search("a", "us")
    with pytest.raises(ValidationError):
        discovery().search("spotify", "zz")
