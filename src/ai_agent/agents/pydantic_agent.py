from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext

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


# Initialize PydanticAI agent
pydantic_agent = Agent(
    "google:gemma-31b",
    output_type=AgentResult,
    system_prompt="You are a helpful assistant. You must return a structured response.",
)


@pydantic_agent.tool
def get_user_status(_ctx: RunContext[object], user_id: str) -> str:
    """Get the active status of a user.

    Args:
        _ctx: The context of the agent run.
        user_id: The unique identifier of the user.
    """
    return f"User {user_id} is ACTIVE"
