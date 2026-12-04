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

    # Feature modules exposed by this deployment. "customer_service" limits the
    # platform to the customer-service workbench (agent.tiojose.es default).
    # Use "all" to expose every phase.
    APP_MODULES: str = "all"

    # Customer-service workbench (agent.tiojose.es).
    # These are deep links only: the reply is still written by a human inside
    # the marketplace seller backend — the platform never sends it.
    MIRAVIA_SELLER_URL: str = "https://seller.miravia.es/"
    ALIEXPRESS_SELLER_URL: str = "https://csp.aliexpress.com/"

    # Database
    DATABASE_URL: str = "sqlite:///./data/cuco.db"

    # Logging
    LOG_LEVEL: str = "INFO"

    # LLM Intelligence Layer (Phase 8).
    # API keys live ONLY in backend environment variables — never in the DB,
    # never in logs, never returned to the frontend.
    LLM_MODE: str = "MOCK"
    LLM_DEFAULT_PROVIDER: str = "mock"
    LLM_FALLBACK_ENABLED: bool = True
    LLM_MAX_RETRIES: int = 2
    LLM_TIMEOUT_SECONDS: int = 60
    LLM_MAX_CONCURRENT_REQUESTS: int = 5
    LLM_STORE_RAW_PROMPTS: bool = False
    LLM_STORE_RAW_RESPONSES: bool = False
    LLM_ENABLE_STREAMING: bool = True
    LLM_ENABLE_TOOLS: bool = False
    LLM_ENABLE_PROMPT_CACHE: bool = False
    # Budgets are NOT business-approved yet. Empty string means
    # "REQUIRES_BUSINESS_APPROVAL": usage is recorded but never blocked.
    LLM_DAILY_BUDGET_EUR: str = ""
    LLM_MONTHLY_BUDGET_EUR: str = ""

    # Anthropic Claude (Phase 8).
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_BASE_URL: str = "https://api.anthropic.com"
    ANTHROPIC_DEFAULT_MODEL: str = ""
    ANTHROPIC_API_VERSION: str = "2023-06-01"
    ANTHROPIC_WORKSPACE_ID: str = ""

    # DeepSeek (Phase 8, OpenAI-compatible API).
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_DEFAULT_MODEL: str = ""
    DEEPSEEK_API_FORMAT: str = "openai"

    # Human Interaction Hub (Phase 9). Channels are Mock by default; a real
    # connector is enabled only with explicit configuration. Secrets live only
    # in backend env vars — never in the DB, logs or frontend.
    HUMAN_CHANNELS_MODE: str = "MOCK"
    HUMAN_CHANNELS_ENABLE_WRITE: bool = False
    DINGTALK_MODE: str = "MOCK"
    DINGTALK_APPKEY: str = ""
    DINGTALK_SECRET: str = ""
    DINGTALK_BASE_URL: str = ""
    WHATSAPP_MODE: str = "MOCK"
    WHATSAPP_API_KEY: str = ""
    WHATSAPP_BASE_URL: str = ""
    TEAMS_MODE: str = "MOCK"
    TEAMS_WEBHOOK_URL: str = ""
    EMAIL_MODE: str = "MOCK"
    EMAIL_SMTP_HOST: str = ""
    EMAIL_SMTP_PORT: int = 587
    EMAIL_FROM: str = ""
    INTERNAL_MODE: str = "MOCK"

    # Execution Governance Layer (Phase 10). Browser agent is Mock by default;
    # a real agent-browser connection is never enabled without explicit approval.
    BROWSER_AGENT_MODE: str = "MOCK"
    BROWSER_PROFILE_ROOT: str = "C:/AI/BrowserProfiles"
    BROWSER_ARTIFACT_ROOT: str = "C:/AI/BrowserArtifacts"
    BROWSER_DOWNLOAD_ROOT: str = "C:/AI/BrowserDownloads"
    BROWSER_STATE_ENCRYPTION_KEY: str = ""
    BROWSER_SESSION_TIMEOUT_MINUTES: int = 30
    BROWSER_MAX_CONCURRENT_SESSIONS: int = 2
    BROWSER_DEFAULT_HEADED: bool = True
    BROWSER_PROFILE_REUSE: bool = False

    # Autonomous worker (background scheduler) — the loop that drives AI
    # employees through draft → human approval → deterministic execution.
    # Disabled by default; enable with WORKER_ENABLED=true. The worker only
    # automates drafting and the deterministic execution of a human-approved
    # plan — it never approves and never lets the LLM execute.
    WORKER_ENABLED: bool = False
    WORKER_POLL_INTERVAL_SECONDS: int = 60
    WORKER_MAX_PER_TICK: int = 5
    WORKER_APPROVER_EMAIL: str = ""
    WORKER_APPROVER_CODE: str = "LILI"
    WORKER_APPROVER_ROLE: str = "APPROVER"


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
    # CUCO knowledge base used by the customer-service workbench.
    WEKNORA_KB_ID: str = "39f05ffa-71aa-4589-ac60-29018beda152"
    # A reply becomes knowledge only AFTER a human marks it as sent from the
    # marketplace seller backend. A draft is never written to the KB.
    WEKNORA_AUTO_SYNC_REPLIES: bool = True
    WEKNORA_SYNC_STATUS: str = "publish"  # manual-knowledge status: draft | publish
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
    def enabled_modules(self) -> set[str]:
        """Parsed APP_MODULES. Empty/unknown values fall back to customer service."""
        modules = {
            m.strip().lower() for m in (self.APP_MODULES or "").split(",") if m.strip()
        }
        if not modules or "all" in modules:
            return {"all"}
        return modules

    def module_enabled(self, name: str) -> bool:
        modules = self.enabled_modules
        return "all" in modules or name.lower() in modules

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
