from pydantic import BaseModel, Field
from pydantic_ai import Agent

from ai_agent.config import settings  # noqa: F401
from ai_agent.prompts.pydantic_prompt import PYDANTIC_SYSTEM_PROMPT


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




# Initialize PydanticAI agent
pydantic_agent = Agent(
    None,
    output_type=AgentResult,
    system_prompt=PYDANTIC_SYSTEM_PROMPT,
    defer_model_check=True,
)

# Register tools — must be imported after agent is defined
from ai_agent.tools import pydantic_tools as _  # noqa: F401, E402
