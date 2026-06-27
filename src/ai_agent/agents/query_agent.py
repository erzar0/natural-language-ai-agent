"""SQL generation and execution agent.

Receives a :class:`~ai_agent.agents.planner_agent.QueryPlan` from the
planning agent and is responsible for:
1. Translating the plan into a valid Snowflake SELECT statement.
2. Executing the query safely via
   :class:`~ai_agent.services.snowflake.SnowflakeService`.
3. Returning a grounded, human-readable answer.
"""

import logging

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from ai_agent.agents.planner_agent import QueryPlan
from ai_agent.services.snowflake import SnowflakeService

from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)

MAX_PRINTED_ROWS = 50
_PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


@lru_cache(maxsize=1)
def _load_query_prompt() -> str:
    """Load and cache the query system prompt from disk."""
    prompt_path = _PROMPTS_DIR / "query_system_prompt.md"
    logger.info("Loading query system prompt from %s", prompt_path)
    return prompt_path.read_text(encoding="utf-8")


class QueryAgentResult(BaseModel):
    """Result model containing the agent's textual answer and query info."""

    success: bool = Field(
        description="Whether the query was answered successfully."
    )
    explanation: str = Field(
        description="Textual explanation/grounded answer for the user."
    )
    generated_sql: str | None = Field(
        default=None,
        description="The SQL query that was generated and executed, if any.",
    )
    error_message: str | None = Field(
        default=None,
        description="Detailed error message if execution failed.",
    )


query_agent: Agent[SnowflakeService, QueryAgentResult] = Agent(
    "google-cloud:gemini-flash-lite-latest",
    deps_type=SnowflakeService,
    output_type=QueryAgentResult,
    system_prompt=_load_query_prompt(),
)

# Register tools — must be imported after agent is defined
from ai_agent.tools import query_tools as _  # noqa: F401, E402


def build_plan_message(plan: QueryPlan) -> str:
    """Serialize a QueryPlan into a prompt message for the SQL agent."""
    lines = [
        f"Goal: {plan.goal}",
        f"Tables: {', '.join(plan.target_tables)}",
        f"Columns: {', '.join(plan.relevant_columns)}",
        f"Geographic filter: {plan.geographic_filter or 'none'}",
        f"Year: {plan.year}",
        f"Aggregation hint: {plan.aggregation_hint or 'none'}",
        f"Notes: {plan.feasibility_note or 'none'}",
    ]
    return "\n".join(lines)
