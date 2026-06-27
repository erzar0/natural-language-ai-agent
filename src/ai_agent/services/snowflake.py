"""Snowflake database service for querying cloud data warehouse tables."""

import asyncio
import logging
from dataclasses import dataclass, field

import snowflake.connector
from snowflake.connector import SnowflakeConnection
from snowflake.connector.cursor import SnowflakeCursor

from ai_agent.config import settings

logger = logging.getLogger(__name__)


@dataclass
class TableInfo:
    """Metadata about a Snowflake table."""

    database: str
    schema: str
    name: str
    kind: str
    rows: int | None = None
    created_on: str | None = None
    comment: str | None = None


@dataclass
class SnowflakeService:
    """Service for interacting with a Snowflake data warehouse.

    Manages connection lifecycle and provides both sync and async methods
    for discovering databases, schemas, and tables within the configured
    account. Async methods use ``asyncio.to_thread`` to offload blocking
    I/O to the default executor.
    """

    account: str | None = field(default_factory=lambda: settings.snowflake_account)
    user: str | None = field(default_factory=lambda: settings.snowflake_user)
    password: str | None = field(default_factory=lambda: settings.snowflake_password)
    warehouse: str | None = field(default_factory=lambda: settings.snowflake_warehouse)
    database: str | None = field(default_factory=lambda: settings.snowflake_database)
    schema_name: str | None = field(default_factory=lambda: settings.snowflake_schema)

    _connection: SnowflakeConnection | None = field(
        default=None, init=False, repr=False
    )

    # ── Sync connection management ──────────────────────────────────────

    def connect(self) -> SnowflakeConnection:
        """Establish a Snowflake connection using configured credentials.

        Returns:
            Active SnowflakeConnection instance.

        Raises:
            snowflake.connector.errors.DatabaseError: If connection fails.
            ValueError: If required credentials are missing.
        """
        if self._connection and not self._connection.is_closed():
            return self._connection

        if not all([self.account, self.user, self.password]):
            msg = (
                "Snowflake credentials are not fully configured. "
                "Set SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, and SNOWFLAKE_PASSWORD."
            )
            raise ValueError(msg)

        logger.info(
            "Connecting to Snowflake account=%s warehouse=%s",
            self.account,
            self.warehouse,
        )

        self._connection = snowflake.connector.connect(
            account=self.account,
            user=self.user,
            password=self.password,
            warehouse=self.warehouse,
            database=self.database,
            schema=self.schema_name,
        )
        return self._connection

    def close(self) -> None:
        """Close the active Snowflake connection if open."""
        if self._connection and not self._connection.is_closed():
            self._connection.close()
            logger.info("Snowflake connection closed")
        self._connection = None

    def _cursor(self) -> SnowflakeCursor:
        """Get a cursor from the active connection, connecting if needed."""
        conn = self.connect()
        return conn.cursor()

    def list_databases(self) -> list[str]:
        """List all accessible databases in the Snowflake account.

        Returns:
            List of database names.
        """
        cur = self._cursor()
        try:
            cur.execute("SHOW DATABASES")
            rows = cur.fetchall()
            # Column index 1 is the database name in SHOW DATABASES output
            databases = [row[1] for row in rows]
            logger.info("Found %d databases", len(databases))
            return databases
        finally:
            cur.close()

    def list_schemas(self, database: str | None = None) -> list[str]:
        """List all schemas within a database.

        Args:
            database: Target database name. Falls back to the configured default.

        Returns:
            List of schema names.
        """
        db = database or self.database
        cur = self._cursor()
        try:
            cur.execute(f'SHOW SCHEMAS IN DATABASE "{db}"')
            rows = cur.fetchall()
            schemas = [row[1] for row in rows]
            logger.info("Found %d schemas in database %s", len(schemas), db)
            return schemas
        finally:
            cur.close()

    def list_tables(
        self,
        database: str | None = None,
        schema: str | None = None,
    ) -> list[TableInfo]:
        """List all tables within a database and schema.

        Args:
            database: Target database name. Falls back to the configured default.
            schema: Target schema name. Falls back to the configured default.

        Returns:
            List of TableInfo objects with table metadata.
        """
        db = database or self.database
        sch = schema or self.schema_name
        cur = self._cursor()
        try:
            cur.execute(f'SHOW TABLES IN "{db}"."{sch}"')
            rows = cur.fetchall()
            description = cur.description or []
            col_names = [col[0].lower() for col in description]

            tables: list[TableInfo] = []
            for row in rows:
                row_dict = dict(zip(col_names, row, strict=False))
                tables.append(
                    TableInfo(
                        database=str(row_dict.get("database_name", db)),
                        schema=str(row_dict.get("schema_name", sch)),
                        name=str(row_dict.get("name", "")),
                        kind=str(row_dict.get("kind", "TABLE")),
                        rows=int(row_dict["rows"])
                        if row_dict.get("rows") is not None
                        else None,
                        created_on=str(row_dict.get("created_on", "")),
                        comment=str(row_dict.get("comment", "")),
                    )
                )

            logger.info("Found %d tables in %s.%s", len(tables), db, sch)
            return tables
        finally:
            cur.close()

    def list_all_tables(self) -> dict[str, dict[str, list[TableInfo]]]:
        """Discover all tables across all schemas in the configured database.

        Returns:
            Nested dict mapping ``{schema_name: [TableInfo, ...]}``,
            wrapped under the database key.
        """
        db = self.database
        schemas = self.list_schemas(db)

        result: dict[str, dict[str, list[TableInfo]]] = {str(db): {}}
        for sch in schemas:
            try:
                tables = self.list_tables(database=db, schema=sch)
                result[str(db)][sch] = tables
                logger.info("Schema %s.%s: %d tables", db, sch, len(tables))
            except Exception:
                logger.warning(
                    "Could not list tables in %s.%s — skipping",
                    db,
                    sch,
                    exc_info=True,
                )
                result[str(db)][sch] = []

        return result

    def read_table(
        self,
        table_name: str,
        database: str | None = None,
        schema: str | None = None,
        limit: int = 1000,
    ) -> tuple[list[str], list[tuple[object, ...]]]:
        """Read rows from a specific table.

        Args:
            table_name: Name of the table to query.
            database: Target database. Falls back to configured default.
            schema: Target schema. Falls back to configured default.
            limit: Maximum number of rows to fetch.

        Returns:
            A tuple of (column_names, rows).
        """
        db = database or self.database
        sch = schema or self.schema_name
        fqn = f'"{db}"."{sch}"."{table_name}"'

        cur = self._cursor()
        try:
            cur.execute(f"SELECT * FROM {fqn} LIMIT {limit}")
            columns = [col[0] for col in (cur.description or [])]
            rows = cur.fetchall()
            logger.info("Read %d rows from %s (limit=%d)", len(rows), fqn, limit)
            return columns, rows
        finally:
            cur.close()

    def __enter__(self) -> SnowflakeService:
        self.connect()
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    async def aconnect(self) -> SnowflakeConnection:
        """Async variant of :meth:`connect`."""
        return await asyncio.to_thread(self.connect)

    async def aclose(self) -> None:
        """Async variant of :meth:`close`."""
        await asyncio.to_thread(self.close)

    async def alist_databases(self) -> list[str]:
        """Async variant of :meth:`list_databases`."""
        return await asyncio.to_thread(self.list_databases)

    async def alist_schemas(self, database: str | None = None) -> list[str]:
        """Async variant of :meth:`list_schemas`."""
        return await asyncio.to_thread(self.list_schemas, database)

    async def alist_tables(
        self,
        database: str | None = None,
        schema: str | None = None,
    ) -> list[TableInfo]:
        """Async variant of :meth:`list_tables`."""
        return await asyncio.to_thread(self.list_tables, database, schema)

    async def alist_all_tables(
        self,
    ) -> dict[str, dict[str, list[TableInfo]]]:
        """Async variant of :meth:`list_all_tables`."""
        return await asyncio.to_thread(self.list_all_tables)

    async def aread_table(
        self,
        table_name: str,
        database: str | None = None,
        schema: str | None = None,
        limit: int = 1000,
    ) -> tuple[list[str], list[tuple[object, ...]]]:
        """Async variant of :meth:`read_table`."""
        return await asyncio.to_thread(
            self.read_table, table_name, database, schema, limit
        )

    def execute_query(
        self,
        query: str,
    ) -> tuple[list[str], list[tuple[object, ...]]]:
        """Execute an arbitrary SQL query on Snowflake.

        Args:
            query: The SQL query statement to run.

        Returns:
            A tuple of (column_names, rows).
        """
        cur = self._cursor()
        try:
            logger.info("Executing custom SQL query: %s", query)
            cur.execute(query)
            columns = [col[0] for col in (cur.description or [])]
            rows = cur.fetchall()
            return columns, rows
        finally:
            cur.close()

    async def aexecute_query(
        self,
        query: str,
    ) -> tuple[list[str], list[tuple[object, ...]]]:
        """Async variant of :meth:`execute_query`."""
        return await asyncio.to_thread(self.execute_query, query)

    async def __aenter__(self) -> SnowflakeService:
        await self.aconnect()
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()
