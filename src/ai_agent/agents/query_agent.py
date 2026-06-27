"""SQL generation and execution agent.

Receives a :class:`~ai_agent.agents.planner_agent.QueryPlan` from the
planning agent and is responsible for:
1. Translating the plan into a valid Snowflake SELECT statement.
2. Executing the query safely via :class:`~ai_agent.services.snowflake.SnowflakeService`.
3. Returning a grounded, human-readable answer.
"""

import logging
import re

from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext

from ai_agent.agents.planner_agent import QueryPlan
from ai_agent.services.snowflake import SnowflakeService

logger = logging.getLogger(__name__)

MAX_PRINTED_ROWS = 50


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


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """\
You are an expert GIS and Census Data Analyst and SQL engineer.
You receive a structured *query plan* that tells you exactly what data is
needed. Your job is to:
1. Build a valid Snowflake SELECT statement from the plan.
2. Execute the query using the execute_sql tool.
3. Return a clear, grounded answer to the user.

DATABASE SCHEMA AND CONVENTIONS:
1. Data Tables:
   - Named: [Year]_CBG_[Topic Prefix] (e.g. `2019_CBG_B19` for income).
   - Core Join Key: `CENSUS_BLOCK_GROUP` (12-digit FIPS string:
     2-digit State + 3-digit County + 6-digit Tract + 1-digit Block Group).
   - Column Names: [Table ID][Type][Index]. E.g. `B01001e1` is estimate,
     `B01001m1` is margin of error.

2. Metadata Tables:
   - `[Year]_METADATA_CBG_FIPS_CODES`: Maps states/counties. Columns:
     `STATE` (e.g. AL), `STATE_FIPS` (e.g. 01), `COUNTY_FIPS` (e.g. 013),
     `COUNTY` (e.g. Butler County), `CLASS_CODE`.
   - `[Year]_METADATA_CBG_GEOGRAPHIC_DATA`: Geometry stats. Columns:
     `CENSUS_BLOCK_GROUP`, `AMOUNT_LAND`, `AMOUNT_WATER`, `LATITUDE`,
     `LONGITUDE`.
   - `[Year]_METADATA_CBG_FIELD_DESCRIPTIONS`: Maps Table IDs to
     descriptions. Columns: `TABLE_ID`, `TABLE_TITLE`, etc.
   - `2020_REDISTRICTING_CBG_DATA`: 2020 Decennial Census redistricting
     table with column codes like `P0010001` (Total Race count).
   - `2020_REDISTRICTING_METADATA_CBG_FIELD_DESCRIPTIONS`: Maps codes.

3. Spatial Geometry Tables:
   - `[Year]_CBG_GEOMETRY`: Contains native `GEOMETRY` column.
   - `[Year]_CBG_GEOMETRY_WKT`: Contains Well-Known Text representation.

QUERY PLAN FORMAT:
You will receive the plan as part of the user message in this format:
  Goal: <what the user wants>
  Tables: <comma-separated table names>
  Columns: <relevant column codes>
  Geographic filter: <optional location>
  Year: <year>
  Aggregation hint: <optional>
  Notes: <optional caveats>

RULES & GUARDRAILS:
1. ONLY SELECT statements are allowed. NEVER run destructive commands.
2. Always use LIMIT 100 or aggregate (SUM, AVG, COUNT) to prevent full scans.
3. For geographic filters, join the target table with
   `[Year]_METADATA_CBG_FIPS_CODES` using:
   `SUBSTRING(t.CENSUS_BLOCK_GROUP, 1, 2) = f.STATE_FIPS AND
    SUBSTRING(t.CENSUS_BLOCK_GROUP, 3, 3) = f.COUNTY_FIPS`
4. If a query cannot be answered, explain why. Do not invent column names.
"""

# ---------------------------------------------------------------------------
# Agent initialisation
# ---------------------------------------------------------------------------

query_agent: Agent[SnowflakeService, QueryAgentResult] = Agent(
    "google:gemma-31b",
    deps_type=SnowflakeService,
    output_type=QueryAgentResult,
    system_prompt=SYSTEM_PROMPT,
)

# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


@query_agent.tool
async def execute_sql(ctx: RunContext[SnowflakeService], sql: str) -> str:
    """Execute a read-only SQL SELECT statement in Snowflake.

    Args:
        ctx: The RunContext with the SnowflakeService instance.
        sql: The SELECT query string to execute.
    """
    # Guardrail: reject modification keywords
    forbidden = ["insert", "update", "delete", "drop", "alter", "truncate", "create", "merge"]
    sql_lower = sql.lower()
    for word in forbidden:
        if re.search(r"\b" + re.escape(word) + r"\b", sql_lower):
            return f"Error: The query contains a forbidden keyword: '{word}'"

    if not sql_lower.strip().startswith("select"):
        return "Error: Only SELECT queries are permitted."

    service: SnowflakeService = ctx.deps
    try:
        columns, rows = await service.aexecute_query(sql)
        if not rows:
            return "Query returned 0 rows."
        limited_rows = rows[:MAX_PRINTED_ROWS]
        result_lines = [" | ".join(columns)]
        for row in limited_rows:
            result_lines.append(" | ".join(str(val) for val in row))
        if len(rows) > MAX_PRINTED_ROWS:
            result_lines.append(f"... (truncated, total rows: {len(rows)})")
        return "\n".join(result_lines)
    except Exception as e:
        logger.error("Failed to execute SQL query: %s", sql, exc_info=True)
        return f"Database Error: {e}"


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
