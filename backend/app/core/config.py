"""Application configuration loaded from environment variables / .env file.

Nothing in this project may be hardcoded; all values flow through this module.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve stable filesystem locations regardless of the current working directory.
# config.py lives at backend/app/core/config.py
BACKEND_DIR = Path(__file__).resolve().parents[2]   # backend/
PROJECT_ROOT = BACKEND_DIR.parent                    # project root
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"


class Settings(BaseSettings):
    """Runtime settings. Values are read from environment variables / `.env`."""

    # Application
    APP_NAME: str = "CUCO AI Workforce"
    APP_ENV: str = "development"
    APP_SECRET: str = "change-me"

    # Database
    DATABASE_URL: str = "sqlite:///./data/cuco.db"

    # Logging
    LOG_LEVEL: str = "INFO"

    # AI providers (reserved for future phases — not used in Phase 0)
    CLAUDE_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""

    # Integrations (reserved for future phases — not used in Phase 0)
    WEKNORA_URL: str = ""
    CUMORA_URL: str = ""
    DINGTALK_APPKEY: str = ""
    DINGTALK_SECRET: str = ""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def resolved_database_url(self) -> str:
        """Resolve a relative SQLite path against the project root so the
        database location is stable regardless of the current working directory."""
        url = self.DATABASE_URL
        prefix = "sqlite:///"
        if url.startswith(prefix):
            path = url[len(prefix):]
            if path.startswith("./") or path.startswith("../"):
                absolute = (PROJECT_ROOT / path).resolve()
                return f"sqlite:///{absolute}"
        return url


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()


settings = get_settings()
