from datetime import datetime

from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from freelance_aggregator.sources.enums import (
    SourcePermissionStatus,
    SourceRunStatus,
)
from freelance_aggregator.sources.models import Source, SourceRun
from freelance_aggregator.sources.permissions import can_collect


def get_due_sources(
    session: Session,
    now: datetime,
) -> list[Source]:
    statement = (
        select(Source)
        .where(
            Source.is_enabled.is_(True),
            Source.permission_status == SourcePermissionStatus.APPROVED,
            or_(
                Source.next_fetch_at.is_(None),
                Source.next_fetch_at <= now,
            ),
            ~exists().where(
                SourceRun.source_id == Source.id,
                SourceRun.status == SourceRunStatus.RUNNING,
            ),
        )
        .order_by(
            Source.next_fetch_at.asc().nulls_first(),
            Source.id,
        )
    )

    sources = session.scalars(statement).all()

    return [source for source in sources if can_collect(source)]
