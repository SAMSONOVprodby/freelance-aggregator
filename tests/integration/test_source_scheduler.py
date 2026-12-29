import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from freelance_aggregator.core.config import get_settings
from freelance_aggregator.db.engine import create_sync_engine
from freelance_aggregator.db.session import create_sync_session_factory
from freelance_aggregator.sources.enums import (
    SourcePermissionStatus,
    SourceType,
)
from freelance_aggregator.sources.models import Source
from freelance_aggregator.sources.scheduler import get_due_sources

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_INTEGRATION_TESTS") != "1",
        reason="Integration tests are disabled",
    ),
]


def make_source(**overrides) -> Source:
    data = {
        "name": "Scheduler Test Source",
        "slug": f"scheduler-test-{uuid4()}",
        "type": SourceType.SYNTHETIC,
        "adapter_key": "synthetic",
        "is_enabled": True,
        "permission_status": SourcePermissionStatus.APPROVED,
        "permission_details": {
            "collection_allowed": True,
        },
    }

    data.update(overrides)

    return Source(**data)


def test_get_due_sources():
    engine = create_sync_engine(get_settings())
    session_factory = create_sync_session_factory(engine)

    now = datetime.now(UTC)

    try:
        with session_factory() as session:
            sources = [
                make_source(
                    next_fetch_at=None,
                ),
                make_source(
                    next_fetch_at=now - timedelta(minutes=5),
                ),
                make_source(
                    next_fetch_at=now,
                ),
                make_source(
                    next_fetch_at=now + timedelta(minutes=5),
                ),
                make_source(
                    is_enabled=False,
                ),
                make_source(
                    permission_status=SourcePermissionStatus.PENDING,
                ),
                make_source(
                    permission_details={
                        "collection_allowed": False,
                    },
                ),
            ]

            session.add_all(sources)
            session.flush()

            result = get_due_sources(session, now)

            test_ids = {source.id for source in sources}

            result_ids = [source.id for source in result if source.id in test_ids]

            assert result_ids == [
                sources[0].id,
                sources[1].id,
                sources[2].id,
            ]

            session.rollback()
    finally:
        engine.dispose()
