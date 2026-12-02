"""Clearly-labelled synthetic demo data. Never presented as live store data."""

from __future__ import annotations

import random
from datetime import date, timedelta

from .models import SOURCE_DEMO
from .normalize import normalize

_NEGATIVE = [
    ("The app is slow and crashes every time I open it", 1),
    ("Login error again, I cannot sign in with my password", 1),
    ("Payment failed but I was still charged. Refund is taking forever", 1),
    ("No internet connection message even though my network is fine", 2),
    ("Navigation is confusing and the interface feels cluttered", 2),
    ("Too many bugs after the last update, search is broken", 1),
    ("Loading takes ages and the screen freezes", 2),
]
_POSITIVE = [
    ("Great app, works perfectly and looks beautiful", 5),
    ("Excellent service and very helpful support", 5),
    ("Love the new design, easy to use", 5),
    ("Fast, reliable and simple. Highly recommend", 4),
]
_NEUTRAL = [("The app is installed on my phone", 3), ("Used it for a week, it is okay", 3)]
_FEATURE = [
    ("Please add dark mode, it would be great for night use", 4),
    ("It would be nice to have offline downloads. Wish you would add that", 4),
    ("Can you add support for multiple profiles? Currently missing", 3),
]


def synthetic_rows(today: date | None = None, days: int = 28, seed: int = 7) -> list[tuple[str, str, int]]:
    """Deterministic rows with a mild improving trend so the demo exercises every chart."""
    rng = random.Random(seed)
    today = today or date.today()
    rows: list[tuple[str, str, int]] = []
    for offset in range(days):
        day = today - timedelta(days=days - 1 - offset)
        progress = offset / max(1, days - 1)
        for k in range(rng.randint(3, 6)):
            roll = rng.random()
            if roll < 0.42 - 0.2 * progress:
                text, rating = rng.choice(_NEGATIVE)
            elif roll < 0.72:
                text, rating = rng.choice(_POSITIVE)
            elif roll < 0.88:
                text, rating = rng.choice(_FEATURE)
            else:
                text, rating = rng.choice(_NEUTRAL)
            # Suffix keeps near-identical reviews distinct without inventing personal data.
            rows.append((f"{text} (demo #{offset}-{k})", f"{day.isoformat()}T{9 + k}:00:00Z", rating))
    return rows


def synthetic_reviews(today: date | None = None):  # type: ignore[no-untyped-def]
    return normalize(synthetic_rows(today), SOURCE_DEMO, origin="synthetic")
