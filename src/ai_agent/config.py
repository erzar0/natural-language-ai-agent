from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = (
        "postgresql://postgres:password@localhost:5432/ai_agent_db"
    )
    async_database_url: str = (
        "postgresql+asyncpg://postgres:password@localhost:5432/ai_agent_db"
    )

    # API Keys
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None

    # LangSmith Tracing
    langsmith_tracing: bool = False
    langsmith_endpoint: str = "https://api.smith.langchain.com"
    langsmith_api_key: str | None = None
    langsmith_project: str = "ai-agent"

    # E2B Sandbox
    e2b_api_key: str | None = None


settings = Settings()
