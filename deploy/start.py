#!/usr/bin/env python3
"""Render entrypoint: validate PORT, render Nginx config and supervise all app processes."""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    raw_port = os.environ.get("PORT", "10000")
    if not re.fullmatch(r"[0-9]{1,5}", raw_port):
        raise SystemExit("PORT must be an integer between 1024 and 65535")
    port = int(raw_port)
    if not 1024 <= port <= 65535 or port in {18012, 18013, 19099}:
        raise SystemExit("PORT is outside the allowed range or reserved by Render")

    os.environ.setdefault("SIGNAL_ENV", "production")
    os.environ.setdefault("SIGNAL_DATABASE_URL", "sqlite:////app/var/signal.db")
    os.environ.setdefault("SIGNAL_ALLOWED_ORIGINS", "https://signal-2-0.onrender.com")
    os.environ.setdefault("SIGNAL_TRUST_PROXY", "true")
    os.environ.setdefault("SIGNAL_ROOT_PATH", "/backend")
    os.environ.setdefault("BACKEND_URL", "http://127.0.0.1:8000")
    os.environ.setdefault("SIGNAL_API_URL", "http://127.0.0.1:8000")

    for directory in ("/tmp/nginx/client_body", "/tmp/nginx/proxy", "/tmp/nginx/fastcgi", "/tmp/nginx/uwsgi", "/tmp/nginx/scgi"):
        Path(directory).mkdir(parents=True, exist_ok=True)

    template = (ROOT / "deploy" / "nginx.conf.template").read_text(encoding="utf-8")
    rendered = template.replace("${PORT}", str(port))
    config_path = Path("/tmp/nginx.conf")
    config_path.write_text(rendered, encoding="utf-8")

    check = subprocess.run(["/usr/sbin/nginx", "-t", "-c", str(config_path)], check=False)
    if check.returncode:
        return check.returncode
    os.execv("/usr/bin/supervisord", ["supervisord", "-n", "-c", str(ROOT / "deploy" / "supervisord.conf")])
    return 0


if __name__ == "__main__":
    sys.exit(main())
