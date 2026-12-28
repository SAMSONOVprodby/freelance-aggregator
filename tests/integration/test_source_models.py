import os
import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from freelance_aggregator.core.config import Settings
from freelance_aggregator.db.engine import create_sync_engine
from freelance_aggregator.db.session import create_sync_session_factory
from freelance_aggregator.sources.enums import (
    SourcePermissionStatus,
    SourceRunStatus,
    SourceType,
)
from freelance_aggregator.sources.models import Source, SourceRun

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_INTEGRATION_TESTS") != "1",
        reason="Integration tests are disabled",
    ),
]


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_sync_engine(Settings())
    session_factory = create_sync_session_factory(engine)

    try:
        with session_factory() as session:
            try:
                yield session
            finally:
                session.rollback()
    finally:
        engine.dispose()


def test_create_source(session: Session) -> None:
    source = Source(
        name="Synthetic Source",
        slug=f"test-{uuid.uuid4().hex}",
        type=SourceType.SYNTHETIC,
        adapter_key="synthetic",
        config={"page_size": 50},
    )

    session.add(source)
    session.flush()

    source_id = source.id
    session.expunge_all()

    saved_source = session.get(Source, source_id)

    assert saved_source is not None
    assert isinstance(saved_source.id, uuid.UUID)
    assert saved_source.name == "Synthetic Source"
    assert saved_source.type is SourceType.SYNTHETIC
    assert saved_source.is_enabled is False
    assert saved_source.permission_status is SourcePermissionStatus.PENDING
    assert saved_source.fetch_interval == 300
    assert saved_source.permission_details == {}
    assert saved_source.config == {"page_size": 50}
    assert saved_source.created_at.tzinfo is not None


def test_create_source_run(session: Session) -> None:
    source = Source(
        name="Synthetic Source",
        slug=f"test-{uuid.uuid4().hex}",
        type=SourceType.SYNTHETIC,
        adapter_key="synthetic",
    )

    session.add(source)
    session.flush()

    source_run = SourceRun(source_id=source.id)

    session.add(source_run)
    session.flush()

    run_id = source_run.id
    source_id = source.id

    session.expunge_all()

    statement = (
        select(SourceRun)
        .options(selectinload(SourceRun.source))
        .where(SourceRun.id == run_id)
    )

    saved_run = session.scalars(statement).one()

    assert isinstance(saved_run.id, uuid.UUID)
    assert saved_run.source_id == source_id
    assert saved_run.status is SourceRunStatus.RUNNING
    assert saved_run.collected_count == 0
    assert saved_run.finished_at is None
    assert saved_run.error_message is None
    assert saved_run.source.id == source_id
    assert saved_run.source.name == "Synthetic Source"
