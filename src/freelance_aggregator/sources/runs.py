from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from freelance_aggregator.sources.enums import SourceRunStatus
from freelance_aggregator.sources.models import SourceRun


def start_source_run(
    session: Session,
    source_id: UUID,
) -> SourceRun:
    run = SourceRun(
        source_id=source_id,
        status=SourceRunStatus.RUNNING,
        started_at=datetime.now(UTC),
    )

    session.add(run)
    session.flush()

    return run


def complete_source_run(
    run: SourceRun,
    collected_count: int,
) -> None:
    run.status = SourceRunStatus.SUCCESS
    run.collected_count = collected_count
    run.error_message = None
    run.finished_at = datetime.now(UTC)


def fail_source_run(
    run: SourceRun,
    error: Exception,
) -> None:
    run.status = SourceRunStatus.FAILED
    run.error_message = type(error).__name__
    run.finished_at = datetime.now(UTC)
