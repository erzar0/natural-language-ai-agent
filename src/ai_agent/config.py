from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent


class Constants:
    """Centralized non-secret application constants.

    Anything tunable but not environment-/secret-driven lives here so the rest
    of the codebase references a single source of truth.  Secrets and
    deployment-specific values belong in :class:`Settings` instead.
    """

    # --- Repository paths ---
    REPO_ROOT: Path = _REPO_ROOT
    JSON_DESCRIPTIONS_DIR: Path = _REPO_ROOT / "docs" / "descriptions" / "json"
    EMBEDDINGS_DIR: Path = _REPO_ROOT / "docs" / "embeddings"

    # --- ACS data ---
    ACS_YEARS: tuple[int, ...] = (2019, 2020)

    # --- LLM / agents ---
    AGENT_MODEL: str = "google:gemini-flash-lite-latest"
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 1000

    # --- Agent graph ---
    MAX_RETRIES: int = 1
    HISTORY_TURNS: int = 6
    MAX_PRINTED_ROWS: int = 50

    # --- Column search index ---
    EMBED_MODEL: str = "Snowflake/snowflake-arctic-embed-l-v2.0"
    BM25_WEIGHT: float = 0.4
    VEC_WEIGHT: float = 0.6
    COLUMN_SEARCH_LIMIT: int = 15


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LangSmith Tracing
    langsmith_tracing: bool = False
    langsmith_endpoint: str = "https://api.smith.langchain.com"
    langsmith_api_key: str | None = None
    langsmith_project: str = "ai-agent"

    # Snowflake Settings
    snowflake_account: str | None = None
    snowflake_user: str | None = None
    snowflake_password: str | None = None
    snowflake_warehouse: str | None = None
    snowflake_database: str | None = None
    snowflake_schema: str | None = None


settings = Settings()
