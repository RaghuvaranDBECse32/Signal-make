import pytest

from signal_core.config import ConfigError, Settings


def test_defaults_are_valid_and_secret_free():
    s = Settings.from_env({})
    assert s.database_kind == "sqlite" and not s.groq_enabled
    assert "groq_api_key" not in s.public_dict()


def test_groq_key_is_hidden_from_repr_and_public_dict():
    s = Settings.from_env({"GROQ_API_KEY": "gsk_secret"})
    assert s.groq_enabled
    assert "gsk_secret" not in repr(s) and "gsk_secret" not in str(s.public_dict())


@pytest.mark.parametrize(
    "env",
    [
        {"SIGNAL_ENV": "staging"},
        {"SIGNAL_DATABASE_URL": "mysql://x"},
        {"SIGNAL_ALLOWED_ORIGINS": "*"},
        {"SIGNAL_ALLOWED_ORIGINS": "not-a-url"},
        {"SIGNAL_ALLOWED_ORIGINS": "http://a.com/path"},
        {"SIGNAL_ENV": "production", "SIGNAL_ALLOWED_ORIGINS": "http://example.com"},
        {"SIGNAL_MAX_UPLOAD_BYTES": "abc"},
        {"SIGNAL_RATE_LIMIT_PER_MINUTE": "0"},
        {"SIGNAL_TRUST_PROXY": "maybe"},
        {"SIGNAL_LOG_LEVEL": "LOUD"},
        {"SIGNAL_HTTP_TIMEOUT_SECONDS": "999"},
    ],
)
def test_invalid_configuration_is_rejected(env):
    with pytest.raises(ConfigError):
        Settings.from_env(env)


def test_production_requires_https_origins_but_allows_localhost():
    s = Settings.from_env({"SIGNAL_ENV": "production", "SIGNAL_ALLOWED_ORIGINS": "https://a.app, http://localhost:3000"})
    assert s.is_production and len(s.allowed_origins) == 2


def test_postgres_url_detected():
    assert Settings.from_env({"SIGNAL_DATABASE_URL": "postgresql://u:p@h/db"}).database_kind == "postgresql"
