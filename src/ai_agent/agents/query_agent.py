import logging
import re

from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext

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


# Define the system prompt for the SQL agent
SYSTEM_PROMPT = """You are an expert GIS and Census Data Analyst.
Your goal is to answer questions using SafeGraph Open Census data on Snowflake.

DATABASE SCHEMA AND CONVENTIONS:
1. Data Tables:
   - Named: [Year]_CBG_[Topic Prefix] (e.g. `2019_CBG_B19` for income).
   - Core Join Key: `CENSUS_BLOCK_GROUP` (12-digit string FIPS code:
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

RULES & GUARDRAILS:
1. ONLY SELECT statements are allowed. NEVER run destructive commands.
2. Always put limits (LIMIT 100) or run aggregations (SUM, AVG) to
   prevent querying millions of rows.
3. If the query asks about a specific county or state, join the target
   table (e.g. `2019_CBG_B19`) with `METADATA_CBG_FIPS_CODES` using:
   `SUBSTRING(t.CENSUS_BLOCK_GROUP, 1, 2) = f.STATE_FIPS AND
   SUBSTRING(t.CENSUS_BLOCK_GROUP, 3, 3) = f.COUNTY_FIPS`
4. If a query cannot be answered, explain why. Do not make up columns.
"""

# Initialize query agent
query_agent = Agent(
    "google:gemma-31b",
    deps_type=SnowflakeService,
    output_type=QueryAgentResult,
    system_prompt=SYSTEM_PROMPT,
)


@query_agent.tool
async def execute_sql(ctx: RunContext[SnowflakeService], sql: str) -> str:
    """Execute a read-only SQL SELECT statement in Snowflake.

    Args:
        ctx: The RunContext with the SnowflakeService instance.
        sql: The SELECT query string to execute.
    """
    # Guardrail: Check for modification keywords
    forbidden = [
        "insert",
        "update",
        "delete",
        "drop",
        "alter",
        "truncate",
        "create",
        "merge",
    ]
    sql_lower = sql.lower()
    for word in forbidden:
        if re.search(r"\b" + re.escape(word) + r"\b", sql_lower):
            return (
                f"Error: The query contains a forbidden keyword: '{word}'"
            )

    if not sql_lower.strip().startswith("select"):
        return "Error: Only SELECT queries are permitted."

    service: SnowflakeService = ctx.deps
    try:
        columns, rows = await service.aexecute_query(sql)
        # Format output as a readable text-based representation
        if not rows:
            return "Query returned 0 rows."
        # Limit rows printed in context
        limited_rows = rows[:MAX_PRINTED_ROWS]
        result_lines = []
        result_lines.append(" | ".join(columns))
        for row in limited_rows:
            result_lines.append(" | ".join(str(val) for val in row))
        if len(rows) > MAX_PRINTED_ROWS:
            result_lines.append(
                f"... (truncated, total rows: {len(rows)})"
            )
        return "\n".join(result_lines)
    except Exception as e:
        logger.error("Failed to execute SQL query: %s", sql, exc_info=True)
        return f"Database Error: {e}"


@query_agent.tool
async def search_column_descriptions(
    ctx: RunContext[SnowflakeService], year: int, search_term: str
) -> str:
    """Search for Census Table IDs and Column definitions using keywords.

    Args:
        ctx: The RunContext with the SnowflakeService instance.
        year: The vintage year (2019 or 2020) of the metadata.
        search_term: The search keyword (e.g. 'poverty', 'income', 'race').
    """
    service: SnowflakeService = ctx.deps
    tbl = f"{year}_METADATA_CBG_FIELD_DESCRIPTIONS"
    sql = f"""
    SELECT
      TABLE_ID, TABLE_TITLE, FIELD_LEVEL_1,
      FIELD_LEVEL_2, FIELD_LEVEL_3, FIELD_LEVEL_4
    FROM "{service.database}"."{service.schema_name}"."{tbl}"
    WHERE LOWER(TABLE_TITLE) LIKE LOWER('%{search_term}%')
       OR LOWER(FIELD_LEVEL_2) LIKE LOWER('%{search_term}%')
       OR LOWER(FIELD_LEVEL_3) LIKE LOWER('%{search_term}%')
    LIMIT 20
    """
    try:
        _, rows = await service.aexecute_query(sql)
        if not rows:
            return (
                f"No columns found matching '{search_term}' for year {year}."
            )
        lines = []
        for r in rows:
            table_id, title, f1, f2, f3, f4 = r
            levels = [x for x in (f1, f2, f3, f4) if x]
            lines.append(
                f"TableID: {table_id} | Title: {title} | Levels: {levels}"
            )
        return "\n".join(lines)
    except Exception as e:
        return f"Error searching metadata: {e}"
