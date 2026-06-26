import asyncio
import contextlib
import os

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from testcontainers.postgres import PostgresContainer

# We set test environment variables before anything imports the config
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["DATABASE_URL"] = "postgresql://test:test@localhost:5433/test_db"
os.environ["ASYNC_DATABASE_URL"] = (
    "postgresql+asyncpg://test:test@localhost:5433/test_db"
)


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def postgres_container():
    """Launch postgres testcontainer with PostGIS image."""
    # We use postgis/postgis which includes spatial extensions.
    container = PostgresContainer("postgis/postgis:17-3.5")
    try:
        container.start()
        yield container
    except Exception:
        # If docker is not running or testcontainers fails, we yield None
        yield None
    finally:
        if container.get_wrapped_container():
            container.stop()


@pytest.fixture(scope="session")
async def test_engine(postgres_container):
    """Setup a database engine using the testcontainer."""
    if not postgres_container:
        pytest.skip("Docker/Testcontainers is not available.")

    # Get connection url
    host = postgres_container.get_container_host_ip()
    port = postgres_container.get_exposed_port(5432)
    user = postgres_container.username
    password = postgres_container.password
    db = postgres_container.dbname

    async_url = f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{db}"

    # Setup async engine
    engine = create_async_engine(async_url, future=True)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(test_engine):
    """Fixture to get a clean DB session per test, wrapped in a transaction."""
    from ai_agent.db.models import Base  # noqa: PLC0415

    # Create tables
    async with test_engine.begin() as conn:
        # Enable extensions (if not pre-installed, try to create them)
        await conn.execute(sa.text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";'))
        with contextlib.suppress(Exception):
            await conn.execute(sa.text('CREATE EXTENSION IF NOT EXISTS "vector";'))
        with contextlib.suppress(Exception):
            await conn.execute(sa.text('CREATE EXTENSION IF NOT EXISTS "postgis";'))

        await conn.run_sync(Base.metadata.create_all)

    # Session setup
    async_session_factory = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session_factory() as session:
        yield session

    # Drop tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
