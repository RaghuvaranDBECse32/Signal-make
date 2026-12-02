"""Shared test helpers (deterministic scorer; no VADER download or network needed)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from signal_core.normalize import normalize
from signal_core.sentiment import classify

SAMPLE_CSV = Path(__file__).resolve().parents[1] / "data" / "sample.csv"
_BAD = ("error", "slow", "failed", "broken", "crash", "confusing", "freez", "terrible", "awful", "internet")


def scorer(text: str) -> dict[str, float]:
    bad = any(w in text.lower() for w in _BAD)
    return {"compound": -0.8 if bad else 0.7, "neg": 0.8 if bad else 0.0, "pos": 0.0 if bad else 0.7, "neu": 0.2}


def analysed(rows: list[tuple], source: str = "Google Play", origin: str = "live") -> pd.DataFrame:
    return classify(normalize(rows, source, origin), scorer)


class FakeHttp:
    """Records calls; returns queued payloads or raises queued exceptions."""

    def __init__(self, *queue):
        self.queue = list(queue)
        self.calls: list[tuple] = []

    def _next(self):
        item = self.queue.pop(0) if len(self.queue) > 1 else self.queue[0]
        if isinstance(item, Exception):
            raise item
        return item

    def get_json(self, url, params=None):
        self.calls.append(("GET", url, params))
        return self._next()

    def post_json(self, url, payload, headers=None):
        self.calls.append(("POST", url, payload, headers))
        return self._next()
