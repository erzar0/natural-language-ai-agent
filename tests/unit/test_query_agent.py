from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic_ai import RunContext

from ai_agent.agents.query_agent import (
    execute_sql,
    search_column_descriptions,
)
from ai_agent.services.snowflake import SnowflakeService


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
    assert "2 | B" in result


@pytest.mark.asyncio
async def test_execute_sql_modification_guardrail() -> None:
    """execute_sql rejects queries with modification keywords."""
    mock_service = MagicMock(spec=SnowflakeService)
    ctx = RunContext(deps=mock_service, model=MagicMock(), usage=MagicMock())

    result = await execute_sql(ctx, "DROP TABLE USERS")
    assert "forbidden keyword" in result.lower()

    result = await execute_sql(ctx, "INSERT INTO USERS VALUES (1)")
    assert "forbidden keyword" in result.lower()


@pytest.mark.asyncio
async def test_search_column_descriptions() -> None:
    """search_column_descriptions queries field descriptions table."""
    mock_service = MagicMock(spec=SnowflakeService)
    mock_service.database = "TEST_DB"
    mock_service.schema_name = "PUBLIC"
    mock_service.aexecute_query = AsyncMock(
        return_value=(
            [
                "TABLE_ID",
                "TABLE_TITLE",
                "FIELD_LEVEL_1",
                "FIELD_LEVEL_2",
                "FIELD_LEVEL_3",
                "FIELD_LEVEL_4",
            ],
            [("B01001", "Sex By Age", "Estimate", "Total", None, None)],
        )
    )
    ctx = RunContext(deps=mock_service, model=MagicMock(), usage=MagicMock())

    result = await search_column_descriptions(ctx, 2019, "sex")
    assert "B01001" in result
    assert "Sex By Age" in result
