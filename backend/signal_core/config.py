"""Validated, server-side configuration loaded from environment variables."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import urlparse


class ConfigError(ValueError):
    """Raised when an environment variable is missing or invalid."""


def _int(env: Mapping[str, str], name: str, default: int, low: int, high: int) -> int:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc
    if not low <= value <= high:
        raise ConfigError(f"{name} must be between {low} and {high}, got {value}")
    return value


def _float(env: Mapping[str, str], name: str, default: float, low: float, high: float) -> float:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from exc
    if not low <= value <= high:
        raise ConfigError(f"{name} must be between {low} and {high}, got {value}")
    return value


def _bool(env: Mapping[str, str], name: str, default: bool) -> bool:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    lowered = raw.strip().lower()
    if lowered in {"1", "true", "yes", "on"}:
        return True
    if lowered in {"0", "false", "no", "off"}:
        return False
    raise ConfigError(f"{name} must be a boolean, got {raw!r}")


def _origins(raw: str, production: bool) -> tuple[str, ...]:
    origins: list[str] = []
    for item in raw.split(","):
        item = item.strip().rstrip("/")
        if not item:
            continue
        if item == "*":
            if production:
                raise ConfigError("SIGNAL_ALLOWED_ORIGINS must not contain '*' in production")
            raise ConfigError("Wildcard origins are not supported; list explicit origins")
        parsed = urlparse(item)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.path:
            raise ConfigError(f"Invalid origin {item!r}; expected scheme://host[:port]")
        if production and parsed.scheme != "https" and parsed.hostname not in {"localhost"}:
            raise ConfigError(f"Origin {item!r} must use https in production")
        origins.append(item)
    if not origins:
        raise ConfigError("SIGNAL_ALLOWED_ORIGINS must list at least one origin")
    return tuple(origins)


@dataclass(frozen=True)
class Settings:
    env: str = "development"
    database_url: str = "sqlite:///./data/signal.db"
    allowed_origins: tuple[str, ...] = ("http://localhost:3000", "http://localhost:8501")
    groq_api_key: str | None = field(default=None, repr=False)
    groq_model: str = "llama-3.3-70b-versatile"
    max_upload_bytes: int = 2 * 1024 * 1024
    max_upload_rows: int = 10_000
    max_reviews_per_source: int = 500
    http_timeout_seconds: float = 15.0
    http_max_retries: int = 3
    cache_ttl_seconds: int = 900
    rate_limit_per_minute: int = 60
    dataset_ttl_days: int = 30
    trust_proxy: bool = False
    log_level: str = "INFO"

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    @property
    def groq_enabled(self) -> bool:
        return bool(self.groq_api_key)

    @property
    def database_kind(self) -> str:
        return "postgresql" if self.database_url.startswith("postgres") else "sqlite"

    def public_dict(self) -> dict[str, object]:
        """Safe-to-expose view: never includes secrets or connection strings."""
        return {
            "env": self.env,
            "database": self.database_kind,
            "groq_enabled": self.groq_enabled,
            "max_upload_bytes": self.max_upload_bytes,
            "max_reviews_per_source": self.max_reviews_per_source,
        }

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Settings:
        env = os.environ if environ is None else environ
        mode = env.get("SIGNAL_ENV", "development").strip().lower()
        if mode not in {"development", "test", "production"}:
            raise ConfigError("SIGNAL_ENV must be development, test or production")
        production = mode == "production"

        database_url = env.get("SIGNAL_DATABASE_URL", cls.database_url).strip()
        if not database_url.startswith(("sqlite:///", "postgresql://", "postgres://")):
            raise ConfigError("SIGNAL_DATABASE_URL must start with sqlite:/// or postgresql://")

        origins = _origins(
            env.get("SIGNAL_ALLOWED_ORIGINS", ",".join(cls.allowed_origins)), production
        )
        key = (env.get("GROQ_API_KEY") or "").strip() or None
        log_level = env.get("SIGNAL_LOG_LEVEL", "INFO").strip().upper()
        if log_level not in {"DEBUG", "INFO", "WARNING", "ERROR"}:
            raise ConfigError("SIGNAL_LOG_LEVEL must be DEBUG, INFO, WARNING or ERROR")

        return cls(
            env=mode,
            database_url=database_url,
            allowed_origins=origins,
            groq_api_key=key,
            groq_model=(env.get("SIGNAL_GROQ_MODEL") or cls.groq_model).strip(),
            max_upload_bytes=_int(env, "SIGNAL_MAX_UPLOAD_BYTES", cls.max_upload_bytes, 1024, 20_000_000),
            max_upload_rows=_int(env, "SIGNAL_MAX_UPLOAD_ROWS", cls.max_upload_rows, 1, 100_000),
            max_reviews_per_source=_int(env, "SIGNAL_MAX_REVIEWS_PER_SOURCE", cls.max_reviews_per_source, 10, 2000),
            http_timeout_seconds=_float(env, "SIGNAL_HTTP_TIMEOUT_SECONDS", cls.http_timeout_seconds, 1, 60),
            http_max_retries=_int(env, "SIGNAL_HTTP_MAX_RETRIES", cls.http_max_retries, 0, 5),
            cache_ttl_seconds=_int(env, "SIGNAL_CACHE_TTL_SECONDS", cls.cache_ttl_seconds, 0, 86_400),
            rate_limit_per_minute=_int(env, "SIGNAL_RATE_LIMIT_PER_MINUTE", cls.rate_limit_per_minute, 1, 10_000),
            dataset_ttl_days=_int(env, "SIGNAL_DATASET_TTL_DAYS", cls.dataset_ttl_days, 1, 3650),
            trust_proxy=_bool(env, "SIGNAL_TRUST_PROXY", False),
            log_level=log_level,
        )
