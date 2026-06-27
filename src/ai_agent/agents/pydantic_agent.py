from pydantic import BaseModel, Field
from pydantic_ai import Agent

from ai_agent.config import settings  # noqa: F401


class AgentResult(BaseModel):
    """Structured response model from the AI."""

    response: str = Field(description="The final textual response to the user.")
    confidence: float = Field(
        description="The confidence score of the response, between 0.0 and 1.0."
    )
    suggested_actions: list[str] = Field(
        default_factory=list,
        description="List of suggested actions for the user to take.",
    )


from functools import lru_cache
from pathlib import Path

_PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


@lru_cache(maxsize=1)
def _load_pydantic_prompt() -> str:
    """Load and cache the pydantic system prompt from disk."""
    prompt_path = _PROMPTS_DIR / "pydantic_system_prompt.md"
    return prompt_path.read_text(encoding="utf-8")


# Initialize PydanticAI agent
pydantic_agent = Agent(
    "google-cloud:gemini-flash-lite-latest",
    output_type=AgentResult,
    system_prompt=_load_pydantic_prompt(),
)

# Register tools — must be imported after agent is defined
from ai_agent.tools import pydantic_tools as _  # noqa: F401, E402
