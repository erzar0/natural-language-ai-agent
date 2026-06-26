import logging
from typing import Any

import litellm

from ai_agent.config import settings

logger = logging.getLogger(__name__)

# Configure API keys dynamically from settings
if settings.openai_api_key:
    litellm.openai_key = settings.openai_api_key
if settings.anthropic_api_key:
    litellm.anthropic_key = settings.anthropic_api_key


async def acompletion(
    model: str,
    messages: list[dict[str, str]],
    temperature: float = 0.7,
    max_tokens: int = 1000,
    **kwargs: Any,
) -> Any:
    """Asynchronous LLM completion wrapper using LiteLLM.

    Args:
        model: The LLM model name (e.g., 'gpt-4o', 'claude-3-5-sonnet-20240620').
        messages: Chat messages list like [{'role': 'user', 'content': 'hi'}].
        temperature: Sampling temperature.
        max_tokens: Maximum tokens to generate.
        **kwargs: Additional parameters passed to litellm.acompletion.
    """
    try:
        logger.info("Calling model %s via LiteLLM", model)
        return await litellm.acompletion(  # pyrefly: ignore
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
    except Exception as e:
        logger.error("Error in LiteLLM completion: %s", e)
        raise
