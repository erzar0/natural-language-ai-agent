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
from pydantic_ai import Agent, RunContext

from ai_agent.sql import metadata as metadata_queries
from ai_agent.services.snowflake import SnowflakeService

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Prompt loading — cached at module level
# ---------------------------------------------------------------------------

_PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


@lru_cache(maxsize=1)
def _load_planner_prompt() -> str:
    """Load and cache the planner system prompt from disk.

    Uses ``functools.lru_cache`` so the file is read exactly once per
    process lifetime regardless of how many agent invocations occur.
    """
    prompt_path = _PROMPTS_DIR / "planner_system_prompt.txt"
    logger.info("Loading planner system prompt from %s", prompt_path)
    return prompt_path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------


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
        description="The ACS vintage year to target (2016–2020).",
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


# ---------------------------------------------------------------------------
# Agent initialisation — prompt loaded from cache
# ---------------------------------------------------------------------------

planner_agent: Agent[SnowflakeService, QueryPlan] = Agent(
    "google:gemma-31b",
    deps_type=SnowflakeService,
    output_type=QueryPlan,
    system_prompt=_load_planner_prompt(),
)

# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


@planner_agent.tool
async def search_column_descriptions(
    ctx: RunContext[SnowflakeService], year: int, search_term: str
) -> str:
    """Search the Census metadata for table/column descriptions by keyword.

    Args:
        ctx: RunContext carrying the SnowflakeService.
        year: The ACS vintage year (e.g. 2019).
        search_term: Keyword to search for (e.g. 'poverty', 'income', 'race').
    """
    service: SnowflakeService = ctx.deps
    sql = metadata_queries.search_column_descriptions(
        database=service.database,
        schema=service.schema_name,
        year=year,
        search_term=search_term,
    )
    try:
        _, rows = await service.aexecute_query(sql)
        if not rows:
            return f"No metadata found matching '{search_term}' for year {year}."
        lines = []
        for r in rows:
            table_id, title, f1, f2, f3, f4 = r
            levels = [x for x in (f1, f2, f3, f4) if x]
            lines.append(f"TableID: {table_id} | Title: {title} | Levels: {levels}")
        return "\n".join(lines)
    except Exception as e:
        return f"Error searching metadata: {e}"


@planner_agent.tool
async def search_fips_codes(
    ctx: RunContext[SnowflakeService], year: int, location: str
) -> str:
    """Look up state and county FIPS codes for a given location name.

    Args:
        ctx: RunContext carrying the SnowflakeService.
        year: The ACS vintage year (e.g. 2019).
        location: Partial name of a state or county (e.g. 'Alabama', 'Colbert').
    """
    service: SnowflakeService = ctx.deps
    sql = metadata_queries.search_fips_codes(
        database=service.database,
        schema=service.schema_name,
        year=year,
        location=location,
    )
    try:
        _, rows = await service.aexecute_query(sql)
        if not rows:
            return f"No FIPS codes found for location '{location}'."
        lines = [
            f"State: {state} (FIPS {sfips}) | County: {county} (FIPS {cfips})"
            for state, sfips, cfips, county in rows
        ]
        return "\n".join(lines)
    except Exception as e:
        return f"Error searching FIPS codes: {e}"
