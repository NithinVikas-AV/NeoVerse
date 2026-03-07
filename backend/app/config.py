"""
config.py — Application Configuration

WHY THIS FILE:
  Centralizes ALL configuration in one place. Uses Pydantic Settings to
  automatically read from environment variables and .env files.

  Benefits over scattered os.getenv() calls:
  - Type validation at startup (crashes early if a required key is missing)
  - IDE autocomplete for config values
  - Single source of truth for all settings
  - Easy to override in tests

WHAT IT DOES:
  Defines a Settings class that maps env vars to typed Python attributes.
  A module-level `settings` singleton is created so other modules just import it.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── LLM Providers ─────────────────────────────────────────────────────────
    gemini_api_key: str = ""
    groq_api_key: str = ""
    huggingface_api_key: str = ""

    # ── Retrieval ──────────────────────────────────────────────────────────────
    tavily_api_key: str = ""

    # ── Database ───────────────────────────────────────────────────────────────
    # asyncpg driver required for async SQLAlchemy
    database_url: str = "postgresql+asyncpg://ssdlc:ssdlc_pass@localhost:5432/ssdlc_db"

    # ── Ollama (Local Judge) ───────────────────────────────────────────────────
    # WHY OLLAMA: Local inference = zero marginal cost for judge calls.
    # The judge runs after EVERY module — potentially thousands of calls per day.
    ollama_base_url: str = "http://localhost:11434"
    ollama_judge_model: str = "llama3"

    # ── App ────────────────────────────────────────────────────────────────────
    app_env: str = "development"
    log_level: str = "INFO"
    secret_key: str = "change_this_in_production"

    # ── LLM Model Names ────────────────────────────────────────────────────────
    # These can be overridden per-module, but these are the defaults.
    gemini_model: str = "gemini-2.5-flash"
    groq_model: str = "llama-3.3-70b-versatile"


@lru_cache
def get_settings() -> Settings:
    """
    lru_cache ensures only one Settings instance is created.
    WHY: Pydantic reads .env on every instantiation — caching avoids
    redundant file I/O and keeps the singleton pattern.
    """
    return Settings()


# Module-level singleton for easy import: `from app.config import settings`
settings = get_settings()
