"""Unit tests for the Snowflake service class."""

from unittest.mock import MagicMock, patch

from ai_agent.services.snowflake import SnowflakeService, TableInfo


class TestSnowflakeService:
    """Tests for SnowflakeService connection and query methods."""

    def _make_service(self) -> SnowflakeService:
        return SnowflakeService(
            account="test-account",
            user="test-user",
            password="test-password",
            warehouse="test-wh",
            database="TEST_DB",
            schema_name="PUBLIC",
        )

    def test_connect_missing_credentials(self) -> None:
        """Service raises ValueError when credentials are incomplete."""
        svc = SnowflakeService(account=None, user=None, password=None)
        try:
            svc.connect()
            raise AssertionError("Expected ValueError")
        except ValueError as e:
            assert "credentials" in str(e).lower()

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    def test_connect_creates_connection(self, mock_connect: MagicMock) -> None:
        """Service creates a connection with the configured parameters."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        conn = svc.connect()

        assert conn is mock_conn
        mock_connect.assert_called_once_with(
            account="test-account",
            user="test-user",
            password="test-password",
            warehouse="test-wh",
            database="TEST_DB",
            schema="PUBLIC",
        )

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    def test_connect_reuses_open_connection(self, mock_connect: MagicMock) -> None:
        """Calling connect() twice reuses the existing open connection."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        svc.connect()
        svc.connect()

        mock_connect.assert_called_once()

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    def test_close(self, mock_connect: MagicMock) -> None:
        """Close shuts down the underlying connection."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        svc.connect()
        svc.close()

        mock_conn.close.assert_called_once()

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    def test_list_databases(self, mock_connect: MagicMock) -> None:
        """list_databases returns database names from SHOW DATABASES."""
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [
            ("2024-01-01", "DB_ONE", "N", "N"),
            ("2024-01-02", "DB_TWO", "N", "N"),
        ]
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        databases = svc.list_databases()

        assert databases == ["DB_ONE", "DB_TWO"]
        mock_cursor.execute.assert_called_once_with("SHOW DATABASES")

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    def test_list_schemas(self, mock_connect: MagicMock) -> None:
        """list_schemas returns schema names from SHOW SCHEMAS."""
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [
            ("2024-01-01", "PUBLIC", "N"),
            ("2024-01-01", "INFORMATION_SCHEMA", "N"),
        ]
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        schemas = svc.list_schemas("TEST_DB")

        assert schemas == ["PUBLIC", "INFORMATION_SCHEMA"]
        mock_cursor.execute.assert_called_once_with(
            'SHOW SCHEMAS IN DATABASE "TEST_DB"'
        )

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    def test_list_tables(self, mock_connect: MagicMock) -> None:
        """list_tables returns TableInfo from SHOW TABLES output."""
        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("created_on",),
            ("name",),
            ("database_name",),
            ("schema_name",),
            ("kind",),
            ("comment",),
            ("rows",),
        ]
        mock_cursor.fetchall.return_value = [
            ("2024-01-01", "USERS", "TEST_DB", "PUBLIC", "TABLE", "", 100),
            ("2024-01-02", "EVENTS", "TEST_DB", "PUBLIC", "TABLE", "Event log", 5000),
        ]
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        tables = svc.list_tables()

        assert len(tables) == 2
        assert tables[0] == TableInfo(
            database="TEST_DB",
            schema="PUBLIC",
            name="USERS",
            kind="TABLE",
            rows=100,
            created_on="2024-01-01",
            comment="",
        )
        assert tables[1].name == "EVENTS"
        assert tables[1].rows == 5000

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    def test_read_table(self, mock_connect: MagicMock) -> None:
        """read_table returns column names and row data."""
        mock_cursor = MagicMock()
        mock_cursor.description = [("ID",), ("NAME",), ("AGE",)]
        mock_cursor.fetchall.return_value = [
            (1, "Alice", 30),
            (2, "Bob", 25),
        ]
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        columns, rows = svc.read_table("USERS", limit=10)

        assert columns == ["ID", "NAME", "AGE"]
        assert len(rows) == 2
        assert rows[0] == (1, "Alice", 30)

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    def test_context_manager(self, mock_connect: MagicMock) -> None:
        """Service supports context manager protocol."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        with svc as s:
            assert s is svc

        mock_conn.close.assert_called_once()

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    def test_list_all_tables(self, mock_connect: MagicMock) -> None:
        """list_all_tables discovers tables across all schemas."""
        mock_cursor = MagicMock()

        # First call: SHOW SCHEMAS
        # Second call: SHOW TABLES for PUBLIC
        # Third call: SHOW TABLES for RAW
        schemas_result = [
            ("2024-01-01", "PUBLIC", "N"),
            ("2024-01-01", "RAW", "N"),
        ]
        public_desc = [
            ("created_on",),
            ("name",),
            ("database_name",),
            ("schema_name",),
            ("kind",),
            ("comment",),
            ("rows",),
        ]
        public_tables = [
            ("2024-01-01", "USERS", "TEST_DB", "PUBLIC", "TABLE", "", 100),
        ]
        raw_tables = [
            ("2024-01-01", "EVENTS", "TEST_DB", "RAW", "TABLE", "", 500),
            ("2024-01-02", "LOGS", "TEST_DB", "RAW", "TABLE", "", 2000),
        ]

        call_count = 0

        def side_effect(query: str) -> None:
            nonlocal call_count
            if "SHOW SCHEMAS" in query:
                mock_cursor.fetchall.return_value = schemas_result
                mock_cursor.description = None
            elif "PUBLIC" in query:
                mock_cursor.fetchall.return_value = public_tables
                mock_cursor.description = public_desc
            elif "RAW" in query:
                mock_cursor.fetchall.return_value = raw_tables
                mock_cursor.description = public_desc
            call_count += 1

        mock_cursor.execute.side_effect = side_effect

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        result = svc.list_all_tables()

        assert "TEST_DB" in result
        assert len(result["TEST_DB"]["PUBLIC"]) == 1
        assert result["TEST_DB"]["PUBLIC"][0].name == "USERS"
        assert len(result["TEST_DB"]["RAW"]) == 2
        assert result["TEST_DB"]["RAW"][0].name == "EVENTS"


class TestSnowflakeServiceAsync:
    """Tests for async variants of SnowflakeService methods."""

    def _make_service(self) -> SnowflakeService:
        return SnowflakeService(
            account="test-account",
            user="test-user",
            password="test-password",
            warehouse="test-wh",
            database="TEST_DB",
            schema_name="PUBLIC",
        )

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    async def test_aconnect(self, mock_connect: MagicMock) -> None:
        """aconnect delegates to sync connect via to_thread."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        conn = await svc.aconnect()

        assert conn is mock_conn
        mock_connect.assert_called_once()

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    async def test_aclose(self, mock_connect: MagicMock) -> None:
        """aclose delegates to sync close via to_thread."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        await svc.aconnect()
        await svc.aclose()

        mock_conn.close.assert_called_once()

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    async def test_alist_databases(self, mock_connect: MagicMock) -> None:
        """alist_databases returns same result as sync list_databases."""
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [
            ("2024-01-01", "DB_ONE", "N", "N"),
            ("2024-01-02", "DB_TWO", "N", "N"),
        ]
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        databases = await svc.alist_databases()

        assert databases == ["DB_ONE", "DB_TWO"]

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    async def test_alist_tables(self, mock_connect: MagicMock) -> None:
        """alist_tables returns TableInfo objects asynchronously."""
        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("created_on",),
            ("name",),
            ("database_name",),
            ("schema_name",),
            ("kind",),
            ("comment",),
            ("rows",),
        ]
        mock_cursor.fetchall.return_value = [
            ("2024-01-01", "USERS", "TEST_DB", "PUBLIC", "TABLE", "", 100),
        ]
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        tables = await svc.alist_tables()

        assert len(tables) == 1
        assert tables[0].name == "USERS"

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    async def test_aread_table(self, mock_connect: MagicMock) -> None:
        """aread_table returns columns and rows asynchronously."""
        mock_cursor = MagicMock()
        mock_cursor.description = [("ID",), ("NAME",)]
        mock_cursor.fetchall.return_value = [(1, "Alice"), (2, "Bob")]
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        columns, rows = await svc.aread_table("USERS", limit=10)

        assert columns == ["ID", "NAME"]
        assert len(rows) == 2

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    def test_execute_query(self, mock_connect: MagicMock) -> None:
        """execute_query executes arbitrary SQL query and returns results."""
        mock_cursor = MagicMock()
        mock_cursor.description = [("COUNT",)]
        mock_cursor.fetchall.return_value = [(42,)]
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        columns, rows = svc.execute_query("SELECT COUNT(*) FROM USERS")

        assert columns == ["COUNT"]
        assert rows == [(42,)]
        mock_cursor.execute.assert_called_once_with("SELECT COUNT(*) FROM USERS")

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    async def test_aexecute_query(self, mock_connect: MagicMock) -> None:
        """aexecute_query executes arbitrary SQL query asynchronously."""
        mock_cursor = MagicMock()
        mock_cursor.description = [("VAL",)]
        mock_cursor.fetchall.return_value = [("test",)]
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        columns, rows = await svc.aexecute_query("SELECT 'test'")

        assert columns == ["VAL"]
        assert rows == [("test",)]
        mock_cursor.execute.assert_called_once_with("SELECT 'test'")

    @patch("ai_agent.services.snowflake.snowflake.connector.connect")
    async def test_async_context_manager(self, mock_connect: MagicMock) -> None:
        """Service supports async with protocol."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_connect.return_value = mock_conn

        svc = self._make_service()
        async with svc as s:
            assert s is svc

        mock_conn.close.assert_called_once()
