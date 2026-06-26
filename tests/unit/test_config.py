from ai_agent.config import settings


def test_default_config():
    """Verify default configurations are loaded correctly."""
    assert settings.langsmith_tracing is False
