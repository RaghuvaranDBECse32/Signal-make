#!/usr/bin/env python3
"""One-command verification for Signal 2.0 (run from anywhere inside the repo).

    python scripts/verify.py            # layout + git + backend + dashboard + web checks
    python scripts/verify.py --live     # also run live Google Play / App Store tests (needs internet)
    python scripts/verify.py --e2e      # also run Playwright + axe (needs browsers installed)

Honest by design: a check that cannot run (tool or dependency missing) is reported as SKIPPED,
never as PASSED. The exit code is non-zero if any check FAILED. A markdown log is written to
docs/VERIFICATION_LOG.md so real results can be pasted into your submission.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "backend/signal_core/analysis.py", "backend/api/main.py", "backend/requirements.txt",
    "dashboard/app.py", "dashboard/requirements.txt", "web/package.json", "web/src/app/layout.tsx",
    "docker-compose.yml", ".github/workflows/backend.yml", ".github/workflows/web.yml",
    ".github/workflows/security.yml", ".github/dependabot.yml", ".env.example", "README.md",
    "docs/TESTING.md", "docs/SECURITY.md", "docs/TRACEABILITY.md",
    "Dockerfile", "render.yaml", "deploy/start.py", "deploy/nginx.conf.template",
    "deploy/supervisord.conf", "submission/PROJECT_SUMMARY.md",
    "submission/DEMO_SCRIPT.md", "submission/HIDEVS_RESUBMISSION_CHECKLIST.md",
    "docs/assets/dashboard-reference.jpg", "docs/GIT_HISTORY.md",
]
RESULTS: list[tuple[str, str, str]] = []  # (name, status, detail)


def record(name: str, status: str, detail: str = "") -> None:
    RESULTS.append((name, status, detail))
    print(f"[{status:7}] {name}" + (f"  - {detail}" if detail else ""))


def run(name: str, cmd: list[str], cwd: Path, env: dict[str, str] | None = None, timeout: int = 900) -> bool:
    try:
        proc = subprocess.run(cmd, cwd=cwd, env={**os.environ, **(env or {})}, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        record(name, "SKIPPED", f"{cmd[0]} not found")
        return False
    except subprocess.TimeoutExpired:
        record(name, "FAILED", f"timed out after {timeout}s")
        return False
    output_lines = (proc.stdout + "\n" + proc.stderr).strip().splitlines()
    tail = "\n".join(output_lines[-8:])
    if proc.returncode == 0:
        evidence = [line.strip() for line in output_lines if any(token in line.lower() for token in
                    (" passed", "total coverage", "required test coverage", "100%", "compiled", "valid configuration"))]
        detail = " | ".join(evidence[-3:]) if evidence else (output_lines[-1].strip() if output_lines else "")
        record(name, "PASSED", detail)
        return True
    record(name, "FAILED", "\n" + tail)
    return False


def has_module(mod: str) -> bool:
    return subprocess.run([sys.executable, "-c", f"import {mod}"], capture_output=True).returncode == 0


def check_layout() -> None:
    missing = [p for p in REQUIRED if not (ROOT / p).exists()]
    record("Repository layout", "FAILED" if missing else "PASSED", f"missing: {', '.join(missing)}" if missing else f"{len(REQUIRED)} required files present")
    # A package named 'signal' would shadow Python's stdlib module and break uvicorn/asyncio.
    shadow = [str(p.relative_to(ROOT)) for p in ROOT.rglob("signal") if p.is_dir() and (p / "__init__.py").exists() and "node_modules" not in p.parts]
    record("No stdlib-shadowing 'signal' package", "FAILED" if shadow else "PASSED", ", ".join(shadow))
    secret_paths = (".env", "backend/.env", "web/.env.local", "dashboard/.streamlit/secrets.toml")
    present = [name for name in secret_paths if (ROOT / name).exists()]
    record("No local secret files included", "FAILED" if present else "PASSED", ", ".join(present) if present else "no .env or secrets files in the source archive")
    if shutil.which("git") and (ROOT / ".git").exists():
        leaked = [name for name in secret_paths if (ROOT / name).exists() and
                  subprocess.run(["git", "ls-files", "--error-unmatch", name], cwd=ROOT, capture_output=True).returncode == 0]
        record("Git tracked secret scan", "FAILED" if leaked else "PASSED", ", ".join(leaked))
    else:
        record("Git tracked secret scan", "SKIPPED", "source archive has no .git metadata")


def check_git() -> None:
    if not shutil.which("git") or not (ROOT / ".git").exists():
        record("Git history", "SKIPPED", "not a git checkout")
        return
    count = subprocess.run(["git", "rev-list", "--count", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    roots = subprocess.run(["git", "rev-list", "--max-parents=0", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    detail = f"{count} commits, {len(roots)} root commit(s)"
    if len(roots) > 1:
        detail += " (multiple roots: merged histories are preserved)"
    elif (ROOT / "legacy" / "nextjs-original").exists():
        detail += " - legacy/nextjs-original exists but only 1 root; if you used a plain copy, the Next.js history was NOT preserved (use git subtree add)"
    record("Git history", "PASSED", detail)


def check_backend() -> None:
    be = ROOT / "backend"
    if has_module("pytest"):
        cov = ["--cov", "--cov-report=term-missing"] if has_module("pytest_cov") else []
        run("Backend tests (mocked)" + (" + coverage" if cov else ""), [sys.executable, "-m", "pytest", "-q", *cov], be)
    else:
        record("Backend tests (mocked)", "SKIPPED", "pytest not installed: pip install -r backend/requirements-dev.txt")
    for tool, args in (("ruff", ["check", "."]), ("ruff", ["format", "--check", "."]), ("mypy", [])):
        label = f"Backend {tool} {' '.join(args)}".strip()
        if has_module(tool):
            run(label, [sys.executable, "-m", tool, *args], be)
        else:
            record(label, "SKIPPED", f"{tool} not installed")
    if has_module("bandit"):
        run("Backend bandit", [sys.executable, "-m", "bandit", "-q", "-r", "signal_core", "api", "-ll"], be)
    else:
        record("Backend bandit", "SKIPPED", "bandit not installed")


def check_dashboard() -> None:
    if has_module("streamlit") and has_module("pytest"):
        run("Dashboard AppTest", [sys.executable, "-m", "pytest", "-q", "tests"], ROOT / "dashboard")
    else:
        record("Dashboard AppTest", "SKIPPED", "streamlit/pytest not installed: pip install -r dashboard/requirements.txt")


def check_web(e2e: bool) -> None:
    web = ROOT / "web"
    npm = shutil.which("npm")
    if not npm:
        record("Web checks", "SKIPPED", "npm not found (install Node 22+)")
        return
    if not (web / "node_modules").exists():
        record("Web checks", "SKIPPED", "run `cd web && npm install` first")
        return
    for label, script in (("Web lint", "lint"), ("Web typecheck", "typecheck"), ("Web format", "format:check"),
                          ("Web unit tests + coverage", "test:coverage"), ("Web production build", "build")):
        run(label, [npm, "run", script], web, {"BACKEND_URL": "http://localhost:8000"})
    if e2e:
        run("E2E + axe accessibility", ["npx", "playwright", "test"], web, {"CI": "true"}, timeout=1800)
    else:
        record("E2E + axe accessibility", "SKIPPED", "pass --e2e (needs: npx playwright install chromium)")


def check_deployment() -> None:
    """Validate the Render manifest and reverse-proxy template without Docker."""
    try:
        import yaml
        manifest = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))
        services = manifest.get("services", [])
        service = next((item for item in services if item.get("name") == "signal-2-0"), None)
        valid = bool(service and service.get("type") == "web" and service.get("runtime") == "docker"
                     and service.get("plan") == "free" and service.get("dockerfilePath") == "./Dockerfile"
                     and service.get("healthCheckPath") == "/backend/readyz")
        record("Render Free manifest", "PASSED" if valid else "FAILED",
               "one Docker web service, free plan and /backend/readyz health check" if valid else "manifest does not match the expected free Docker service")
    except ImportError:
        record("Render Free manifest", "SKIPPED", "PyYAML not installed")
    except Exception as exc:
        record("Render Free manifest", "FAILED", f"{type(exc).__name__}: {exc}")

    node = shutil.which("node")
    if node:
        run("Next.js config syntax", [node, "--check", "next.config.mjs"], ROOT / "web")
    else:
        record("Next.js config syntax", "SKIPPED", "Node.js not installed")

    nginx = shutil.which("nginx")
    if not nginx:
        record("Nginx config syntax (10000 and 12345)", "SKIPPED", "nginx not installed")
        return
    try:
        template = (ROOT / "deploy" / "nginx.conf.template").read_text(encoding="utf-8")
        required = ("/backend/", "/dashboard/", "try_files", "client_body_temp_path")
        if not all(item in template for item in required):
            record("Nginx route configuration", "FAILED", "required API/dashboard/static routes are missing")
            return
        temp_paths = [Path("/tmp/nginx") / name for name in ("client_body", "proxy", "fastcgi", "uwsgi", "scgi")]
        for item in temp_paths:
            item.mkdir(parents=True, exist_ok=True)
        for port in (10000, 12345):
            config = Path(f"/tmp/signal-nginx-{port}.conf")
            config.write_text(template.replace("${PORT}", str(port)), encoding="utf-8")
            if not run(f"Nginx config syntax (port {port})", [nginx, "-t", "-c", str(config)], ROOT):
                return
    except Exception as exc:
        record("Nginx config syntax", "FAILED", f"{type(exc).__name__}: {exc}")


def check_live(live: bool) -> None:
    if not live:
        record("Live store tests", "SKIPPED", "pass --live (needs internet)")
    elif has_module("pytest"):
        run("Live store tests", [sys.executable, "-m", "pytest", "-q", "-m", "live", "tests/live"], ROOT / "backend", timeout=300)
    else:
        record("Live store tests", "SKIPPED", "pytest not installed")


def write_log() -> None:
    lines = [f"# Verification log\n\nGenerated {datetime.now():%Y-%m-%d %H:%M} by `scripts/verify.py` on this machine.\n",
             "| Check | Status | Detail |", "|---|---|---|"]
    for name, status, detail in RESULTS:
        lines.append(f"| {name} | {status} | {detail.strip().splitlines()[-1] if detail.strip() else ''} |")
    lines.append("\nSKIPPED means the check did not run - it is not a pass. GitHub Actions and deployment URLs are not covered here.\n")
    (ROOT / "docs" / "VERIFICATION_LOG.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--e2e", action="store_true")
    args = parser.parse_args()
    check_layout(); check_git(); check_deployment(); check_backend(); check_dashboard(); check_web(args.e2e); check_live(args.live)
    write_log()
    counts = {s: sum(1 for _, st, _ in RESULTS if st == s) for s in ("PASSED", "FAILED", "SKIPPED")}
    print(f"\nSummary: {counts['PASSED']} passed, {counts['FAILED']} failed, {counts['SKIPPED']} skipped. Log: docs/VERIFICATION_LOG.md")
    return 1 if counts["FAILED"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
