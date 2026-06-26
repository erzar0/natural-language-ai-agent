"""Integration tests for the Snowflake service class."""

import pytest

from ai_agent.config import settings
from ai_agent.services.snowflake import SnowflakeService

# Skip all tests in this file if Snowflake credentials are not configured
pytestmark = pytest.mark.skipif(
    not all(
        [
            settings.snowflake_account,
            settings.snowflake_user,
            settings.snowflake_password,
        ]
    ),
    reason="Snowflake credentials not configured in environment",
)


@pytest.fixture(scope="module")
def snowflake_service() -> SnowflakeService:
    """Fixture providing a configured SnowflakeService instance."""
    return SnowflakeService()


@pytest.mark.asyncio
class TestSnowflakeServiceIntegration:
    """Integration tests executing queries against a live Snowflake instance."""

    async def test_sync_connectivity_and_metadata(
        self, snowflake_service: SnowflakeService
    ) -> None:
        """Verify synchronous connection and metadata discovery operations."""
        with snowflake_service as svc:
            # 1. Databases
            databases = svc.list_databases()
            assert isinstance(databases, list)
            if svc.database:
                assert svc.database.upper() in [db.upper() for db in databases]

            # 2. Schemas
            if svc.database:
                schemas = svc.list_schemas()
                assert isinstance(schemas, list)
                if svc.schema_name:
                    assert svc.schema_name.upper() in [s.upper() for s in schemas]

            # 3. Tables
            if svc.database and svc.schema_name:
                tables = svc.list_tables()
                assert isinstance(tables, list)

                # If tables exist, try reading from the first one
                if tables:
                    table_name = tables[0].name
                    columns, rows = svc.read_table(table_name, limit=5)
                    assert isinstance(columns, list)
                    assert isinstance(rows, list)
                    assert len(rows) <= 5

    async def test_async_connectivity_and_metadata(
        self, snowflake_service: SnowflakeService
    ) -> None:
        """Verify asynchronous connection and metadata discovery operations."""
        async with snowflake_service as svc:
            # 1. Databases
            databases = await svc.alist_databases()
            assert isinstance(databases, list)
            if svc.database:
                assert svc.database.upper() in [db.upper() for db in databases]

            # 2. Schemas
            if svc.database:
                schemas = await svc.alist_schemas()
                assert isinstance(schemas, list)
                if svc.schema_name:
                    assert svc.schema_name.upper() in [s.upper() for s in schemas]

            # 3. Tables
            if svc.database and svc.schema_name:
                tables = await svc.alist_tables()
                assert isinstance(tables, list)

                # 4. List all tables (since it calls list_tables and schemas internally)
                all_tables = await svc.alist_all_tables()
                assert isinstance(all_tables, dict)
                assert svc.database in all_tables

                # If tables exist, try reading from the first one
                if tables:
                    table_name = tables[0].name
                    columns, rows = await svc.aread_table(table_name, limit=5)
                    assert isinstance(columns, list)
                    assert isinstance(rows, list)
                    assert len(rows) <= 5
