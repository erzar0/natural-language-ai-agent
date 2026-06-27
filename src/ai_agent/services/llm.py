import logging
from typing import Any

import litellm

from ai_agent.config import Constants

logger = logging.getLogger(__name__)


async def acompletion(
    model: str,
    messages: list[dict[str, str]],
    temperature: float = Constants.LLM_TEMPERATURE,
    max_tokens: int = Constants.LLM_MAX_TOKENS,
    **kwargs: Any,
) -> Any:
    """Asynchronous litellm completion wrapper.

    Args:
        model: LLM model name
        messages: List of messages with ``role`` and ``content`` keys.
        temperature: Sampling temperature.
        max_tokens: Maximum output tokens.
        **kwargs: Additional parameters passed to litellm.acompletion.
    """
    try:
        logger.info("Calling model %s via litellm", model)
        return await litellm.acompletion(  # pyrefly: ignore[not-callable]
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
    except Exception as e:
        logger.error("Error in litellm completion: %s", e)
        raise
