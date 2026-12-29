import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import UUID, delete, select
from sqlalchemy.orm import Session, sessionmaker

from freelance_aggregator.core.config import get_settings
from freelance_aggregator.db.engine import create_sync_engine
from freelance_aggregator.db.session import create_sync_session_factory
from freelance_aggregator.sources.enums import (
    SourcePermissionStatus,
    SourceRunStatus,
    SourceType,
)
from freelance_aggregator.sources.exceptions import (
    CollectionSkippedError,
)
from freelance_aggregator.sources.models import Source, SourceRun
from freelance_aggregator.sources.recovery import (
    recover_stale_source_runs,
)
from freelance_aggregator.sources.service import (
    collect_source,
    finalize_collection,
    prepare_collection,
)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_INTEGRATION_TESTS") != "1",
        reason="Integration tests are disabled",
    ),
]


@pytest.fixture
def session_factory():
    engine = create_sync_engine(get_settings())

    try:
        yield create_sync_session_factory(engine)
    finally:
        engine.dispose()


@pytest.fixture
def source_id(session_factory):
    with session_factory.begin() as session:
        source = Source(
            name="Collection Service Test Source",
            slug=f"collection-test-{uuid4()}",
            type=SourceType.SYNTHETIC,
            adapter_key="synthetic",
            is_enabled=True,
            permission_status=SourcePermissionStatus.APPROVED,
            permission_details={
                "collection_allowed": True,
            },
            fetch_interval=300,
            config={"batch_size": 5},
        )

        session.add(source)
        session.flush()

        source_id = source.id

    try:
        yield source_id
    finally:
        with session_factory.begin() as session:
            session.execute(delete(SourceRun).where(SourceRun.source_id == source_id))

            session.execute(delete(Source).where(Source.id == source_id))


def test_prepare_collection(session_factory, source_id):
    source, run_id = prepare_collection(
        session_factory,
        source_id,
    )

    assert source.id == source_id

    with session_factory() as session:
        run = session.get(SourceRun, run_id)

        assert run is not None
        assert run.source_id == source_id
        assert run.status == SourceRunStatus.RUNNING
        assert run.collected_count == 0
        assert run.finished_at is None


def test_collect_source_success(session_factory, source_id):
    result = collect_source(
        session_factory,
        source_id,
    )

    assert len(result.opportunities) == 5
    assert result.next_cursor == "5"

    with session_factory() as session:
        source = session.get(Source, source_id)

        run = session.scalars(
            select(SourceRun).where(SourceRun.source_id == source_id)
        ).one()

        assert run.status == SourceRunStatus.SUCCESS
        assert run.collected_count == 5
        assert run.error_message is None
        assert run.finished_at is not None
        assert run.finished_at >= run.started_at

        assert source is not None
        assert source.cursor is None
        assert source.next_fetch_at is not None

        expected = run.finished_at + timedelta(seconds=300)

        assert abs((source.next_fetch_at - expected).total_seconds()) < 1


def test_collect_source_failure(session_factory, source_id):
    with session_factory.begin() as session:
        source = session.get(Source, source_id)

        assert source is not None

        source.adapter_key = "unknown-adapter"

    with pytest.raises(ValueError, match="Unknown source adapter"):
        collect_source(session_factory, source_id)

    with session_factory() as session:
        run = session.scalars(
            select(SourceRun).where(SourceRun.source_id == source_id)
        ).one()

        source = session.get(Source, source_id)

        assert run.status == SourceRunStatus.FAILED
        assert run.error_message == "ValueError"
        assert run.collected_count == 0
        assert run.finished_at is not None

        assert source is not None
        assert source.next_fetch_at is not None
        assert source.next_fetch_at > datetime.now(UTC)
        assert source.cursor is None


def test_collection_permission_denied(
    session_factory,
    source_id,
):
    with session_factory.begin() as session:
        source = session.get(Source, source_id)

        assert source is not None

        source.permission_status = SourcePermissionStatus.PENDING

    with pytest.raises(PermissionError):
        collect_source(session_factory, source_id)

    with session_factory() as session:
        runs = session.scalars(
            select(SourceRun).where(SourceRun.source_id == source_id)
        ).all()

        assert not runs


def test_collection_source_not_found(session_factory):
    with pytest.raises(ValueError, match="Source not found"):
        collect_source(session_factory, uuid4())


def test_collection_already_running(
    session_factory: sessionmaker[Session],
    source_id: UUID,
) -> None:
    prepare_collection(session_factory, source_id)

    with pytest.raises(
        CollectionSkippedError,
        match="Source collection is already running.",
    ):
        prepare_collection(session_factory, source_id)

    with session_factory() as session:
        runs = session.scalars(
            select(SourceRun).where(SourceRun.source_id == source_id)
        ).all()

        assert len(runs) == 1
        assert runs[0].status == SourceRunStatus.RUNNING


def test_collection_not_due(
    session_factory: sessionmaker[Session],
    source_id: UUID,
) -> None:
    with session_factory.begin() as session:
        source = session.get(Source, source_id)
        assert source is not None

        source.next_fetch_at = datetime.now(UTC) + timedelta(minutes=5)

    with pytest.raises(
        CollectionSkippedError,
        match="Source is not due for collection.",
    ):
        prepare_collection(session_factory, source_id)

    with session_factory() as session:
        runs = session.scalars(
            select(SourceRun).where(SourceRun.source_id == source_id)
        ).all()

        assert not runs


def test_concurrent_collection_claim(
    session_factory: sessionmaker[Session],
    source_id: UUID,
) -> None:
    barrier = Barrier(2)

    def claim_source() -> bool:
        barrier.wait(timeout=5)

        try:
            prepare_collection(session_factory, source_id)
        except CollectionSkippedError:
            return False

        return True

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(claim_source)
        second = executor.submit(claim_source)

        results = [
            first.result(timeout=10),
            second.result(timeout=10),
        ]

    assert results.count(True) == 1
    assert results.count(False) == 1

    with session_factory() as session:
        runs = session.scalars(
            select(SourceRun).where(SourceRun.source_id == source_id)
        ).all()

        assert len(runs) == 1
        assert runs[0].status == SourceRunStatus.RUNNING


def make_run_stale(
    session_factory: sessionmaker[Session],
    run_id: UUID,
) -> None:
    with session_factory.begin() as session:
        run = session.get(SourceRun, run_id)
        assert run is not None

        run.started_at = datetime.now(UTC) - timedelta(minutes=10)


def test_recover_stale_source_run(
    session_factory: sessionmaker[Session],
    source_id: UUID,
) -> None:
    _, run_id = prepare_collection(session_factory, source_id)

    make_run_stale(session_factory, run_id)

    recover_stale_source_runs(
        session_factory,
        hard_time_limit=300,
    )

    with session_factory() as session:
        run = session.get(SourceRun, run_id)
        source = session.get(Source, source_id)

        assert run is not None
        assert source is not None

        assert run.status == SourceRunStatus.FAILED
        assert run.error_message == "StaleSourceRunError"
        assert run.finished_at is not None
        assert source.next_fetch_at is not None
        assert source.cursor is None

        expected = run.finished_at + timedelta(seconds=30)

        assert abs((source.next_fetch_at - expected).total_seconds()) < 1


def test_recovery_ignores_active_run(
    session_factory: sessionmaker[Session],
    source_id: UUID,
) -> None:
    _, run_id = prepare_collection(session_factory, source_id)

    recover_stale_source_runs(
        session_factory,
        hard_time_limit=300,
    )

    with session_factory() as session:
        run = session.get(SourceRun, run_id)

        assert run is not None
        assert run.status == SourceRunStatus.RUNNING
        assert run.finished_at is None
        assert run.error_message is None


def test_recovery_is_idempotent(
    session_factory: sessionmaker[Session],
    source_id: UUID,
) -> None:
    _, run_id = prepare_collection(session_factory, source_id)

    make_run_stale(session_factory, run_id)

    recover_stale_source_runs(
        session_factory,
        hard_time_limit=300,
    )

    with session_factory() as session:
        run = session.get(SourceRun, run_id)
        source = session.get(Source, source_id)

        assert run is not None
        assert source is not None
        assert run.status == SourceRunStatus.FAILED

        finished_at = run.finished_at
        next_fetch_at = source.next_fetch_at

    recover_stale_source_runs(
        session_factory,
        hard_time_limit=300,
    )

    with session_factory() as session:
        run = session.get(SourceRun, run_id)
        source = session.get(Source, source_id)

        assert run is not None
        assert source is not None

        assert run.status == SourceRunStatus.FAILED
        assert run.finished_at == finished_at
        assert source.next_fetch_at == next_fetch_at


def test_late_finalization_after_recovery(
    session_factory: sessionmaker[Session],
    source_id: UUID,
) -> None:
    _, run_id = prepare_collection(session_factory, source_id)

    make_run_stale(session_factory, run_id)

    recover_stale_source_runs(
        session_factory,
        hard_time_limit=300,
    )

    with session_factory() as session:
        source = session.get(Source, source_id)
        assert source is not None

        next_fetch_at = source.next_fetch_at

    finalize_collection(
        session_factory,
        run_id,
        collected_count=10,
    )

    with session_factory() as session:
        run = session.get(SourceRun, run_id)
        source = session.get(Source, source_id)

        assert run is not None
        assert source is not None

        assert run.status == SourceRunStatus.FAILED
        assert run.error_message == "StaleSourceRunError"
        assert run.collected_count == 0
        assert source.next_fetch_at == next_fetch_at
