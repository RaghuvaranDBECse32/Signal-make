#!/usr/bin/env python3
"""HTTP smoke test for a local or deployed Signal 2.0 single-origin instance."""
from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request

PATHS = {
    "/": (200, "Signal"),
    "/dashboard/": (200, "streamlit"),
    "/backend/healthz": (200, '"status":"ok"'),
    "/backend/readyz": (200, '"database":true'),
    "/backend/docs": (200, "swagger-ui"),
}


def fetch(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "Signal2.0-smoke/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            body = response.read(250_000).decode("utf-8", errors="replace")
            return response.status, body
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(2000).decode("utf-8", errors="replace")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url", help="e.g. https://signal-2-0.onrender.com")
    parser.add_argument("--retries", type=int, default=1, help="retry each path to allow a sleeping free instance to wake")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    failed = 0
    for path, (expected, marker) in PATHS.items():
        success = False
        for attempt in range(max(1, args.retries)):
            try:
                status, body = fetch(base + path)
                if status == expected and marker.lower() in body.lower():
                    print(f"PASS {path} -> HTTP {status}")
                    success = True
                    break
                detail = f"HTTP {status}; expected marker {marker!r}"
            except Exception as exc:  # transport failures are reported, not hidden
                detail = f"{type(exc).__name__}: {exc}"
            if attempt + 1 < args.retries:
                print(f"WAIT {path}: {detail}")
                time.sleep(8)
        if not success:
            print(f"FAIL {path}: {detail}")
            failed += 1
    print(f"\n{len(PATHS)-failed}/{len(PATHS)} routes passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
