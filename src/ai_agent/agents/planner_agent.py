"""Information-gathering planner agent.

This agent receives a raw natural language question from the user and
produces a structured :class:`QueryPlan` that describes *what* should be
queried — which Census tables to use, which columns are relevant, any
geographic filters, and a plain-English restatement of the goal.

The plan is then passed to the SQL-generation / execution agent
(:mod:`ai_agent.agents.query_agent`) which converts it into a concrete
Snowflake SELECT statement and runs it.

System Prompt Loading
---------------------
The full system prompt is stored in ``src/ai_agent/prompts/planner_system_prompt.txt``
and loaded once at module import time (module-level cache). The prompt embeds
the complete SafeGraph Open Census Data reference: naming conventions, table
catalogue, join rules, CBG geography, metadata lookup tables, and few-shot
planning examples.
"""

import logging
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from ai_agent.services.snowflake import SnowflakeService
from ai_agent.sql import metadata as metadata_queries  # noqa: F401

logger = logging.getLogger(__name__)

_PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


@lru_cache(maxsize=1)
def _load_planner_prompt() -> str:
    """Load and cache the planner system prompt from disk.

    Uses ``functools.lru_cache`` so the file is read exactly once per
    process lifetime regardless of how many agent invocations occur.
    """
    prompt_path = _PROMPTS_DIR / "planner_system_prompt.md"
    logger.info("Loading planner system prompt from %s", prompt_path)
    return prompt_path.read_text(encoding="utf-8")



class QueryPlan(BaseModel):
    """Structured decomposition of a user question into a concrete query plan."""

    goal: str = Field(
        description=(
            "Plain-English restatement of what the user is asking, "
            "stripped of ambiguity."
        )
    )
    target_tables: list[str] = Field(
        description=(
            "Ordered list of Snowflake table names to query or join. "
            "Use the exact Census naming convention, e.g. '2019_CBG_B19'."
        )
    )
    relevant_columns: list[str] = Field(
        description=(
            "Column names (Census field codes) that should appear in the "
            "SELECT or WHERE clauses. Include the join key "
            "CENSUS_BLOCK_GROUP if a join is required."
        )
    )
    geographic_filter: str | None = Field(
        default=None,
        description=(
            "Optional geographic scope expressed in plain English, "
            "e.g. 'Colbert County, Alabama' or 'all US states'. "
            "The SQL agent will translate this into FIPS-based predicates."
        ),
    )
    year: int = Field(
        default=2019,
        description="The ACS vintage year to target (2016-2020).",
    )
    aggregation_hint: str | None = Field(
        default=None,
        description=(
            "Optional hint for how the data should be aggregated, "
            "e.g. 'average by county', 'total for state', 'per CBG'."
        ),
    )
    feasibility_note: str | None = Field(
        default=None,
        description=(
            "Any caveats or notes about data availability or limitations "
            "the SQL agent should be aware of."
        ),
    )


planner_agent: Agent[SnowflakeService, QueryPlan] = Agent(
    "google-cloud:gemini-flash-lite-latest",
    deps_type=SnowflakeService,
    output_type=QueryPlan,
    system_prompt=_load_planner_prompt(),
)

# Register tools — must be imported after agent is defined
from ai_agent.tools import planner_tools as _  # noqa: F401, E402
