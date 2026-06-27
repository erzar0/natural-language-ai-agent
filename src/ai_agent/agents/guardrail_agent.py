"""Input guardrail agent.

Runs first, before any planning or querying, and decides whether the user's
message is in scope (a US Census / demographics question) and safe to act on.
Off-topic, inappropriate, or prompt-injection messages are blocked with a polite
refusal, so the expensive planner → query → verifier pipeline only runs on
legitimate questions.

The agent uses no tools and no database access, keeping it a fast, cheap gate.
"""

import logging

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from ai_agent.prompts.guardrail_prompt import GUARDRAIL_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class GuardrailDecision(BaseModel):
    """Verdict on whether a user message may enter the pipeline."""

    allowed: bool = Field(
        description="True if the message is an in-scope, safe Census/demographics "
        "question that should be answered.",
    )
    category: str = Field(
        default="on_topic",
        description="One of: on_topic, off_topic, inappropriate, injection.",
    )
    refusal: str = Field(
        default="",
        description="Polite user-facing message to show when the request is "
        "blocked. Empty when allowed.",
    )


guardrail_agent: Agent[None, GuardrailDecision] = Agent(
    None,
    output_type=GuardrailDecision,
    system_prompt=GUARDRAIL_SYSTEM_PROMPT,
    defer_model_check=True,
)

DEFAULT_REFUSAL = (
    "I can only help with questions about US population and demographics from the "
    "US Census dataset — for example population, income, housing, or education by "
    "state or county. Try asking me something along those lines!"
)
