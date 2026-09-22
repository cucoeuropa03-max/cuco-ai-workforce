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

    # WeKnora (Phase 4 — the single enterprise knowledge platform).
    # Mode is MOCK by default; LOCAL/REMOTE require explicit configuration and
    # DISABLED degrades knowledge features without taking the platform down.
    WEKNORA_MODE: str = "MOCK"
    WEKNORA_BASE_URL: str = ""
    WEKNORA_API_KEY: str = ""
    WEKNORA_WORKSPACE_ID: str = ""
    WEKNORA_TIMEOUT_SECONDS: int = 15
    WEKNORA_MAX_RETRIES: int = 2
    WEKNORA_VERIFY_SSL: bool = True
    WEKNORA_DEFAULT_LANGUAGE: str = "es"
    # Write access is OFF by default and must be explicitly enabled before any
    # controlled publication may reach the WeKnora write API.
    WEKNORA_ENABLE_WRITE: bool = False
    WEKNORA_ENABLE_MCP: bool = False

    # Cumora (Phase 7 — the collaboration / Agent Office layer).
    # Mode is MOCK by default; never a production connection unless configured.
    CUMORA_MODE: str = "MOCK"
    CUMORA_BASE_URL: str = ""
    CUMORA_API_KEY: str = ""
    CUMORA_WORKSPACE_ID: str = ""
    CUMORA_TIMEOUT_SECONDS: int = 15
    CUMORA_MAX_RETRIES: int = 2
    CUMORA_VERIFY_SSL: bool = True
    CUMORA_ENABLE_WRITE: bool = False
    CUMORA_ENABLE_AGENT_ENGINE: bool = False
    CUMORA_WEBHOOK_SECRET: str = ""
    CUMORA_WEBHOOK_ENABLED: bool = False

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
