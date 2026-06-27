"""Answer-verification agent (LLM-as-a-judge self-critique).

Runs after the query agent has produced a successful result. It re-reads the
user's original question alongside the plan, the generated SQL, and the
explanation, and decides whether the answer faithfully and completely addresses
the request. A negative verdict lets the graph loop back to the planner for one
more attempt instead of surfacing a confidently wrong answer.

The agent does no database access and uses no tools — it is a pure reasoning
check, which keeps it fast and cheap relative to the rest of the pipeline.
"""

import logging

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from ai_agent.agents.planner_agent import QueryPlan
from ai_agent.agents.query_agent import QueryAgentResult
from ai_agent.prompts.verifier_prompt import VERIFIER_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class Verification(BaseModel):
    """Verdict on whether an answer can be trusted and shown to the user."""

    verified: bool = Field(
        description="True only if the answer correctly and completely addresses "
        "the user's question and is grounded in the query.",
    )
    reason: str = Field(
        description="One-sentence justification for the verdict.",
    )
    issues: list[str] = Field(
        default_factory=list,
        description="Concrete problems the planner should fix on a retry. "
        "Empty when verified.",
    )


verifier_agent: Agent[None, Verification] = Agent(
    None,
    output_type=Verification,
    system_prompt=VERIFIER_SYSTEM_PROMPT,
    defer_model_check=True,
)


def build_verification_message(
    question: str, plan: QueryPlan | None, result: QueryAgentResult
) -> str:
    """Serialize the question, plan, SQL, and answer into a review prompt."""
    return "\n".join(
        [
            f"ORIGINAL QUESTION: {question}",
            f"PLAN GOAL: {plan.goal if plan else 'none'}",
            f"GENERATED SQL: {result.generated_sql or 'none'}",
            f"ANSWER: {result.explanation}",
        ]
    )
