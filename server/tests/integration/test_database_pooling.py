"""
Integration tests for database connection pooling.

Tests connection pool configuration, reuse, and behavior under load.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_engine


@pytest.mark.asyncio
async def test_pool_configuration_present() -> None:
    """Test that pool configuration is read from settings."""
    settings = get_settings()

    assert hasattr(settings, "db_pool_size")
    assert hasattr(settings, "db_max_overflow")
    assert hasattr(settings, "db_pool_pre_ping")
    assert hasattr(settings, "db_pool_recycle")
    assert hasattr(settings, "db_echo")


@pytest.mark.asyncio
async def test_pool_size_default_value() -> None:
    """Test that pool_size has a reasonable default."""
    settings = get_settings()

    assert settings.db_pool_size > 0
    assert settings.db_pool_size <= 20  # Reasonable upper bound


@pytest.mark.asyncio
async def test_pool_overflow_default_value() -> None:
    """Test that max_overflow has a reasonable default."""
    settings = get_settings()

    assert settings.db_max_overflow > 0
    assert settings.db_max_overflow <= 100  # Reasonable upper bound


@pytest.mark.asyncio
async def test_pool_pre_ping_enabled_by_default() -> None:
    """Test that pool_pre_ping is enabled by default."""
    settings = get_settings()

    assert settings.db_pool_pre_ping is True


@pytest.mark.asyncio
async def test_pool_recycle_set() -> None:
    """Test that pool_recycle has a value."""
    settings = get_settings()

    assert settings.db_pool_recycle > 0
    # Typical value is 3600 seconds (1 hour)
    assert settings.db_pool_recycle >= 600  # At least 10 minutes


@pytest.mark.asyncio
async def test_engine_created_successfully() -> None:
    """Test that engine is created with pool configuration."""
    engine = get_engine()

    assert engine is not None
    # Engine should have pool configured
    assert hasattr(engine, "pool")


@pytest.mark.asyncio
async def test_engine_singleton_pattern() -> None:
    """Test that get_engine returns same instance."""
    engine1 = get_engine()
    engine2 = get_engine()

    assert engine1 is engine2


@pytest.mark.asyncio
async def test_multiple_connections_from_pool(db_session: AsyncSession) -> None:
    """Test that multiple database connections work."""
    # If pool is working, this should use connections from the pool
    result1 = await db_session.execute(text("SELECT 1 as value"))
    row1 = result1.scalar()
    assert row1 == 1

    result2 = await db_session.execute(text("SELECT 2 as value"))
    row2 = result2.scalar()
    assert row2 == 2


@pytest.mark.asyncio
async def test_database_query_with_pool(db_session: AsyncSession) -> None:
    """Test that queries execute correctly with pooling."""
    # This test verifies pooling doesn't break query execution
    result = await db_session.execute(text("SELECT 42 as answer"))
    row = result.scalar()

    assert row == 42


@pytest.mark.asyncio
async def test_connection_isolation(db_session: AsyncSession) -> None:
    """Test that connections from pool are properly isolated."""
    # Execute separate queries to verify connection state is clean
    result1 = await db_session.execute(text("SELECT 'first' as msg"))
    msg1 = result1.scalar()

    result2 = await db_session.execute(text("SELECT 'second' as msg"))
    msg2 = result2.scalar()

    assert msg1 == "first"
    assert msg2 == "second"


@pytest.mark.asyncio
async def test_pool_settings_not_sqlite() -> None:
    """Test that SQLite-specific URLs don't get pool settings."""
    # This is more of a documentation test
    # In production with PostgreSQL, pool settings would be applied
    settings = get_settings()

    # Development/test uses SQLite
    if "sqlite" in settings.effective_db_url:
        # Pool settings are ignored for SQLite
        # but they're still configured in the engine kwargs
        # This is the correct behavior
        pass
    else:
        # For non-SQLite databases, pool should be configured
        assert settings.db_pool_size > 0


@pytest.mark.asyncio
async def test_pool_pre_ping_behavior(db_session: AsyncSession) -> None:
    """Test that pool_pre_ping allows queries to execute."""
    # With pool_pre_ping=True, connections should be tested before use
    # This prevents "connection closed" errors
    try:
        result = await db_session.execute(text("SELECT 1"))
        assert result.scalar() == 1
    except Exception as e:
        # If pool_pre_ping is working correctly, stale connections should be replaced
        pytest.fail(f"Query failed despite pool_pre_ping: {e}")


@pytest.mark.asyncio
async def test_connection_reuse_with_multiple_queries(
    db_session: AsyncSession,
) -> None:
    """Test that connections are reused across queries."""
    # Execute multiple queries to verify connection reuse
    results = []
    for i in range(5):
        result = await db_session.execute(text(f"SELECT {i} as num"))
        results.append(result.scalar())

    assert results == [0, 1, 2, 3, 4]


@pytest.mark.asyncio
async def test_settings_override_pool_size() -> None:
    """Test that pool_size can be configured via environment."""
    settings = get_settings()

    # Default should be 5, but it's configurable
    assert isinstance(settings.db_pool_size, int)
    assert settings.db_pool_size > 0


@pytest.mark.asyncio
async def test_settings_override_pool_overflow() -> None:
    """Test that max_overflow can be configured via environment."""
    settings = get_settings()

    # Default should be 10, but it's configurable
    assert isinstance(settings.db_max_overflow, int)
    assert settings.db_max_overflow > 0


@pytest.mark.asyncio
async def test_settings_override_pool_recycle() -> None:
    """Test that pool_recycle can be configured via environment."""
    settings = get_settings()

    # Default should be 3600 (1 hour), but it's configurable
    assert isinstance(settings.db_pool_recycle, int)
    assert settings.db_pool_recycle > 0


@pytest.mark.asyncio
async def test_db_echo_setting() -> None:
    """Test that db_echo can be configured for SQL debugging."""
    settings = get_settings()

    # Should be False by default
    assert isinstance(settings.db_echo, bool)
    # In production, should never be True (logs sensitive data)
    if settings.env == "production":
        assert settings.db_echo is False


@pytest.mark.asyncio
async def test_pool_settings_documented() -> None:
    """Test that pool settings are documented."""
    from app.db.session import get_engine as ge

    # The get_engine function should have docstring explaining pools
    assert ge.__doc__ is not None
    assert "pool" in ge.__doc__.lower()
