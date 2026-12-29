from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import exists, select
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


def has_running_source_run(
    session: Session,
    source_id: UUID,
) -> bool:
    statement = select(
        exists().where(
            SourceRun.source_id == source_id,
            SourceRun.status == SourceRunStatus.RUNNING,
        )
    )

    return bool(session.scalar(statement))


def count_consecutive_failures(
    session: Session,
    source_id: UUID,
) -> int:
    statement = (
        select(SourceRun.status)
        .where(
            SourceRun.source_id == source_id,
            SourceRun.status.in_(
                (
                    SourceRunStatus.SUCCESS,
                    SourceRunStatus.FAILED,
                )
            ),
        )
        .order_by(
            SourceRun.started_at.desc(),
            SourceRun.id.desc(),
        )
        .limit(7)
    )

    statuses = session.scalars(statement)

    failure_count = 0

    for status in statuses:
        if status == SourceRunStatus.SUCCESS:
            break

        failure_count += 1

    return failure_count


def get_stale_source_runs(
    session: Session,
    cutoff: datetime,
) -> list[SourceRun]:
    statement = (
        select(SourceRun)
        .where(
            SourceRun.status == SourceRunStatus.RUNNING,
            SourceRun.started_at <= cutoff,
        )
        .order_by(
            SourceRun.started_at,
            SourceRun.id,
        )
    )

    return list(session.scalars(statement))
