"""Unit tests for the planner agent tools."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic_ai import RunContext

from ai_agent.agents.planner_agent import QueryPlan
from ai_agent.agents.query_agent import build_plan_message
from ai_agent.services.snowflake import SnowflakeService
from ai_agent.tools.planner_tools import (
    search_column_descriptions,
    search_fips_codes,
)
from ai_agent.tools.query_tools import execute_sql


def _make_ctx() -> RunContext[SnowflakeService]:
    mock_service = MagicMock(spec=SnowflakeService)
    mock_service.database = "TEST_DB"
    mock_service.schema_name = "PUBLIC"
    return RunContext(deps=mock_service, model=MagicMock(), usage=MagicMock())


# ---------------------------------------------------------------------------
# Planner tools
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_search_column_descriptions_success() -> None:
    """search_column_descriptions returns formatted table/field info."""
    ctx = _make_ctx()
    ctx.deps.aexecute_query = AsyncMock(
        return_value=(
            [
                "TABLE_ID",
                "TABLE_TITLE",
                "FIELD_LEVEL_1",
                "FIELD_LEVEL_2",
                "FIELD_LEVEL_3",
                "FIELD_LEVEL_4",
            ],
            [("B17001", "Poverty Status by Sex", "Estimate", "Total:", None, None)],
        )
    )

    result = await search_column_descriptions(ctx, 2019, "poverty")
    assert "B17001" in result
    assert "Poverty Status by Sex" in result


@pytest.mark.asyncio
async def test_search_column_descriptions_no_results() -> None:
    """search_column_descriptions returns a meaningful message when nothing found."""
    ctx = _make_ctx()
    ctx.deps.aexecute_query = AsyncMock(return_value=([], []))

    result = await search_column_descriptions(ctx, 2019, "nonexistent_xyz")
    assert "No metadata found" in result


@pytest.mark.asyncio
async def test_search_fips_codes_success() -> None:
    """search_fips_codes returns state/county FIPS tuples."""
    ctx = _make_ctx()
    ctx.deps.aexecute_query = AsyncMock(
        return_value=(
            ["STATE", "STATE_FIPS", "COUNTY_FIPS", "COUNTY"],
            [("Alabama", "01", "093", "Limestone County")],
        )
    )

    result = await search_fips_codes(ctx, 2019, "Alabama")
    assert "Alabama" in result
    assert "Limestone County" in result
    assert "01" in result


@pytest.mark.asyncio
async def test_search_fips_codes_no_results() -> None:
    """search_fips_codes returns a meaningful message when nothing found."""
    ctx = _make_ctx()
    ctx.deps.aexecute_query = AsyncMock(return_value=([], []))

    result = await search_fips_codes(ctx, 2019, "Neverland")
    assert "No FIPS codes found" in result


# ---------------------------------------------------------------------------
# build_plan_message helper
# ---------------------------------------------------------------------------


def test_build_plan_message_contains_all_fields() -> None:
    """build_plan_message serializes all QueryPlan fields."""
    plan = QueryPlan(
        goal="Find median household income in Travis County, TX",
        target_tables=["2019_CBG_B19", "2019_METADATA_CBG_FIPS_CODES"],
        relevant_columns=["B19013e1", "CENSUS_BLOCK_GROUP"],
        geographic_filter="Travis County, Texas",
        year=2019,
        aggregation_hint="average by county",
    )

    msg = build_plan_message(plan)
    assert "2019_CBG_B19" in msg
    assert "B19013e1" in msg
    assert "Travis County, Texas" in msg
    assert "2019" in msg
    assert "average by county" in msg


def test_build_plan_message_optional_fields_default() -> None:
    """build_plan_message handles None optional fields gracefully."""
    plan = QueryPlan(
        goal="Total population by state",
        target_tables=["2019_CBG_B01"],
        relevant_columns=["B01001e1"],
    )

    msg = build_plan_message(plan)
    assert "none" in msg.lower()


# ---------------------------------------------------------------------------
# SQL agent tool (smoke tests kept from previous suite)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_execute_sql_success() -> None:
    """execute_sql tool returns formatted table output on success."""
    mock_service = MagicMock(spec=SnowflakeService)
    mock_service.aexecute_query = AsyncMock(
        return_value=(["COL1", "COL2"], [(1, "A"), (2, "B")])
    )
    ctx = RunContext(deps=mock_service, model=MagicMock(), usage=MagicMock())

    result = await execute_sql(ctx, "SELECT * FROM DUMMY")
    assert "COL1 | COL2" in result
    assert "1 | A" in result


@pytest.mark.asyncio
async def test_execute_sql_modification_guardrail() -> None:
    """execute_sql rejects queries with modification keywords."""
    mock_service = MagicMock(spec=SnowflakeService)
    ctx = RunContext(deps=mock_service, model=MagicMock(), usage=MagicMock())

    result = await execute_sql(ctx, "DROP TABLE USERS")
    assert "forbidden keyword" in result.lower()

    result = await execute_sql(ctx, "INSERT INTO USERS VALUES (1)")
    assert "forbidden keyword" in result.lower()
