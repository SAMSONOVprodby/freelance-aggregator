from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from freelance_aggregator.sources.adapters.registry import get_adapter
from freelance_aggregator.sources.models import Source, SourceRun
from freelance_aggregator.sources.permissions import can_collect
from freelance_aggregator.sources.runs import (
    complete_source_run,
    fail_source_run,
    start_source_run,
)
from freelance_aggregator.sources.schemas import CollectionResult


def prepare_collection(
    session_factory: sessionmaker[Session],
    source_id: UUID,
) -> tuple[Source, UUID]:
    with session_factory.begin() as session:
        source = session.get(Source, source_id)

        if source is None:
            raise ValueError("Source not found.")

        if not can_collect(source):
            raise PermissionError("Source collection is not permitted.")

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

        source = session.get(Source, run.source_id)

        if source is None:
            raise ValueError("Source not found.")

        if error is None:
            complete_source_run(run, collected_count)
        else:
            fail_source_run(run, error)

        source.next_fetch_at = datetime.now(UTC) + timedelta(
            seconds=source.fetch_interval,
        )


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
