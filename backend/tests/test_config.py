"""Tests for application configuration loading."""
from app.core.config import Settings

RESERVED_KEYS = [
    "ANTHROPIC_API_KEY",
    "DEEPSEEK_API_KEY",
    "WEKNORA_URL",
    "CUMORA_URL",
    "DINGTALK_APPKEY",
    "DINGTALK_SECRET",
]


def test_settings_defaults():
    s = Settings(_env_file=None)
    assert s.APP_NAME == "CUCO AI Workforce"
    assert s.APP_ENV == "development"
    assert s.DATABASE_URL.startswith("sqlite:///")


def test_settings_env_override(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("APP_NAME", "Test App")
    s = Settings(_env_file=None)
    assert s.APP_ENV == "production"
    assert s.APP_NAME == "Test App"


def test_settings_reserved_keys_present():
    s = Settings(_env_file=None)
    for key in RESERVED_KEYS:
        assert hasattr(s, key), f"missing reserved setting: {key}"


def test_resolved_database_url_is_absolute():
    s = Settings(_env_file=None)
    s.DATABASE_URL = "sqlite:///./data/cuco.db"
    url = s.resolved_database_url
    assert url.startswith("sqlite:///")
    assert not url.startswith("sqlite:///./")
