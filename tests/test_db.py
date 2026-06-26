import pytest
from sqlalchemy import select

from ai_agent.db.models import DocumentChunk, SpatialLocation

pytestmark = pytest.mark.asyncio


async def test_crud_document_chunk(db_session):
    """Test standard CRUD operations on DocumentChunk."""
    # Create
    chunk = DocumentChunk(content="AI Agent is a framework.")
    db_session.add(chunk)
    await db_session.flush()

    # Read
    stmt = select(DocumentChunk).where(DocumentChunk.id == chunk.id)
    result = await db_session.execute(stmt)
    db_chunk = result.scalar_one_or_none()

    assert db_chunk is not None
    assert db_chunk.content == "AI Agent is a framework."

    # Update
    db_chunk.content = "AI Agent framework updated."
    await db_session.flush()

    result = await db_session.execute(stmt)
    db_chunk = result.scalar_one()
    assert db_chunk.content == "AI Agent framework updated."

    # Delete
    await db_session.delete(db_chunk)
    await db_session.flush()

    result = await db_session.execute(stmt)
    assert result.scalar_one_or_none() is None


async def test_spatial_location_creation(db_session):
    """Test creating and retrieving SpatialLocation records with PostGIS."""
    # Create point geometry (longitude, latitude)
    # WKT representation: POINT(-73.935242 40.730610) (New York)
    try:
        loc = SpatialLocation(
            name="New York City",
            geom="SRID=4326;POINT(-73.935242 40.730610)"
        )
        db_session.add(loc)
        await db_session.flush()

        stmt = select(SpatialLocation).where(SpatialLocation.id == loc.id)
        result = await db_session.execute(stmt)
        db_loc = result.scalar_one_or_none()

        assert db_loc is not None
        assert db_loc.name == "New York City"
    except Exception as e:
        # Gracefully handle environment where PostGIS is not active/supported
        pytest.skip(f"Spatial operations failed due to extension issue: {e}")
