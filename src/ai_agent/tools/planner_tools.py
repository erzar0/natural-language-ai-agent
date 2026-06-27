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
from ai_agent.services import column_index
from ai_agent.services.snowflake import SnowflakeService
from ai_agent.sql import metadata as metadata_queries

logger = logging.getLogger(__name__)


@planner_agent.tool
def search_column_descriptions(
    _ctx: RunContext[SnowflakeService], year: int, search_term: str
) -> str:
    """Search Census ACS column descriptions by keyword to find column IDs.

    Searches pre-built local JSON indexes (no Snowflake round-trip required).
    Returns estimate columns only (not margin-of-error).  Use the returned
    ``column`` values directly in SQL as double-quoted identifiers, e.g.
    ``t."B01001e1"``.

    Args:
        _ctx: RunContext (unused; required by the agent framework).
        year: The ACS vintage year (e.g. 2019 or 2020).
        search_term: Keywords to search for (e.g. 'median income').
    """
    results = column_index.search_columns(year=year, query=search_term, limit=15)
    if not results:
        return f"No columns found matching '{search_term}' for year {year}."
    lines = [
        f'Table: {r["table"]} | Column: {r["column"]} | {r["description"]}'
        for r in results
    ]
    return "\n".join(lines)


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
