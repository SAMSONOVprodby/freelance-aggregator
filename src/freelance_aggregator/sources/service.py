from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from freelance_aggregator.sources.adapters.registry import get_adapter
from freelance_aggregator.sources.enums import SourceRunStatus
from freelance_aggregator.sources.exceptions import (
    CollectionSkippedError,
)
from freelance_aggregator.sources.models import Source, SourceRun
from freelance_aggregator.sources.permissions import can_collect
from freelance_aggregator.sources.retry import get_retry_delay
from freelance_aggregator.sources.runs import (
    complete_source_run,
    count_consecutive_failures,
    fail_source_run,
    has_running_source_run,
    start_source_run,
)
from freelance_aggregator.sources.schemas import CollectionResult


def prepare_collection(
    session_factory: sessionmaker[Session],
    source_id: UUID,
) -> tuple[Source, UUID]:
    with session_factory.begin() as session:
        source = session.get(Source, source_id, with_for_update=True)

        if source is None:
            raise ValueError("Source not found.")

        if not can_collect(source):
            raise PermissionError("Source collection is not permitted.")

        if source.next_fetch_at is not None and source.next_fetch_at > datetime.now(
            UTC
        ):
            raise CollectionSkippedError("Source is not due for collection.")

        if has_running_source_run(session, source.id):
            raise CollectionSkippedError("Source collection is already running.")

        run = start_source_run(session, source.id)

        return source, run.id


def finalize_collection(
    session_factory: sessionmaker[Session],
    run_id: UUID,
    collected_count: int = 0,
    error: Exception | None = None,
) -> None:
    with session_factory.begin() as session:
        run = session.get(SourceRun, run_id)

        if run is None:
            raise ValueError("Source run not found.")

        source = session.get(
            Source,
            run.source_id,
            with_for_update=True,
        )

        if source is None:
            raise ValueError("Source not found.")

        session.refresh(run)

        if run.status != SourceRunStatus.RUNNING:
            return

        if error is None:
            complete_source_run(run, collected_count)
            delay = source.fetch_interval
        else:
            fail_source_run(run, error)

            session.flush()

            failure_count = count_consecutive_failures(
                session,
                source.id,
            )

            delay = get_retry_delay(
                error=error,
                failure_count=failure_count,
                fetch_interval=source.fetch_interval,
            )

        source.next_fetch_at = datetime.now(UTC) + timedelta(seconds=delay)


def collect_source(
    session_factory: sessionmaker[Session],
    source_id: UUID,
) -> CollectionResult:
    source, run_id = prepare_collection(
        session_factory,
        source_id,
    )

    try:
        adapter = get_adapter(source.adapter_key)
        result = adapter.collect(source)
    except Exception as error:
        finalize_collection(
            session_factory,
            run_id,
            error=error,
        )
        raise

    finalize_collection(
        session_factory,
        run_id,
        collected_count=len(result.opportunities),
    )

    return result
