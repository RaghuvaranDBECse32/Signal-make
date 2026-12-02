"""Live integration tests. Hit real store endpoints; excluded by default.

Run explicitly:  pytest -m live
They may fail for reasons outside this project (blocking, rate limits, store changes).
"""

import pytest

from signal_core.discovery import AppDiscovery
from signal_core.http import HttpClient
from signal_core.providers.apple import AppleProvider
from signal_core.providers.google_play import GooglePlayProvider

pytestmark = pytest.mark.live


def test_apple_search_and_reviews():
    http = HttpClient(timeout=20)
    out = AppDiscovery(http).search("Spotify", "us", 5)
    apple = [r for r in out.results if r["store"] == "Apple App Store"]
    assert apple, out.warnings
    rows = AppleProvider(http).fetch(apple[0]["app_id"], "us", 20)
    assert rows and all(r[0] for r in rows)


def test_google_reviews():
    rows = GooglePlayProvider(timeout=30).fetch("com.spotify.music", "us", 20)
    assert rows
