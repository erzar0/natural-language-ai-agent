"""Tools registered on :data:`~ai_agent.agents.planner_agent.planner_agent`.

This module must be imported as a side-effect inside ``planner_agent.py``
so that the ``@planner_agent.tool`` decorators execute and register the
functions before any agent run.

.. code-block:: python

    # planner_agent.py
    from ai_agent.tools import planner_tools as _  # noqa: F401
"""

import logging

from pydantic_ai import RunContext

from ai_agent.agents.planner_agent import planner_agent
from ai_agent.services.snowflake import SnowflakeService
from ai_agent.sql import metadata as metadata_queries

logger = logging.getLogger(__name__)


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
            lines.append(
                f"TableID: {table_id} | Title: {title} | Levels: {levels}"
            )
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
