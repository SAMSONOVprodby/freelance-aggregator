"""PostgreSQL integration tests."""

import asyncio
import os

import pytest
from sqlalchemy import text

from freelance_aggregator.core.config import Settings
from freelance_aggregator.db.engine import (
    create_async_engine,
    create_sync_engine,
)
from freelance_aggregator.db.session import (
    create_async_session_factory,
    create_sync_session_factory,
)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_INTEGRATION_TESTS") != "1",
        reason="Integration tests are disabled",
    ),
]


def test_sync_database_connection() -> None:
    settings = Settings()
    engine = create_sync_engine(settings)

    try:
        factory = create_sync_session_factory(engine)

        with factory() as session:
            result = session.execute(text("SELECT 1"))

            assert result.scalar_one() == 1
    finally:
        engine.dispose()


def test_async_database_connection() -> None:
    async def run() -> None:
        settings = Settings()
        engine = create_async_engine(settings)

        try:
            factory = create_async_session_factory(engine)

            async with factory() as session:
                result = await session.execute(text("SELECT 1"))

                assert result.scalar_one() == 1
        finally:
            await engine.dispose()

    asyncio.run(run())
