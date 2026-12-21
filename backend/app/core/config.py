"""Application settings loaded from the repository-root .env file.

Key structure mirrors .env.example. Secret values (GitHub token, LLM API key)
must never be logged.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> parents[3] is the repository root.
_REPO_ROOT = Path(__file__).resolve().parents[3]
_ENV_FILE = _REPO_ROOT / ".env"


class Settings(BaseSettings):
    """Runtime configuration sourced from environment variables and the root .env."""

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    database_url: str = "sqlite:///./repository_intelligence.db"
    repository_workspace: str = "./workspace"

    # GitHub - secret; never log the value.
    github_token: str = ""

    # LLM (OpenAI-compatible endpoint)
    llm_base_url: str = "http://127.0.0.1:11434/v1"
    llm_api_key: str = "local"
    llm_model: str = ""
    llm_timeout_seconds: int = 120
    llm_enabled: bool = False
