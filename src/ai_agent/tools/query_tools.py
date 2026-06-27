"""Tools registered on :data:`~ai_agent.agents.query_agent.query_agent`.

This module must be imported as a side-effect inside ``query_agent.py``
so that the ``@query_agent.tool`` decorators execute and register the
functions before any agent run.

.. code-block:: python

    # query_agent.py
    from ai_agent.tools import query_tools as _  # noqa: F401
"""

import logging
import re

from pydantic_ai import RunContext

from ai_agent.agents.query_agent import MAX_PRINTED_ROWS, query_agent
from ai_agent.services.snowflake import SnowflakeService

logger = logging.getLogger(__name__)

_FORBIDDEN_KEYWORDS = [
    "insert",
    "update",
    "delete",
    "drop",
    "alter",
    "truncate",
    "create",
    "merge",
]


@query_agent.tool
async def execute_sql(ctx: RunContext[SnowflakeService], sql: str) -> str:
    """Execute a read-only SQL SELECT statement in Snowflake.

    Args:
        ctx: The RunContext with the SnowflakeService instance.
        sql: The SELECT query string to execute.
    """
    sql_lower = sql.lower()

    # Guardrail: reject modification keywords
    for word in _FORBIDDEN_KEYWORDS:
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
