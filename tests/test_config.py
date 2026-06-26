from ai_agent.config import settings


def test_default_config():
    """Verify default configurations are loaded correctly."""
    assert settings.database_url is not None
    assert "postgresql" in settings.database_url
    assert settings.langsmith_tracing is False
