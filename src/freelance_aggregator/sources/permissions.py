from sqlalchemy import select
from sqlalchemy.orm import Session

from freelance_aggregator.sources.enums import SourcePermissionStatus
from freelance_aggregator.sources.models import Source


def can_collect(source: Source) -> bool:
    return (
        source.is_enabled
        and source.permission_status == SourcePermissionStatus.APPROVED
        and source.permission_details.get("collection_allowed") is True
    )


def get_collectable_sources(session: Session) -> list[Source]:
    statement = select(Source).where(
        Source.is_enabled.is_(True),
        Source.permission_status == SourcePermissionStatus.APPROVED,
    )

    sources = session.scalars(statement).all()

    return [source for source in sources if can_collect(source)]
