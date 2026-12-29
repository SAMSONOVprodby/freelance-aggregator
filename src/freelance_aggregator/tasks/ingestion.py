import logging
from datetime import UTC, datetime
from uuid import UUID

from freelance_aggregator.core.config import get_settings
from freelance_aggregator.sources.enums import SourceType
from freelance_aggregator.sources.exceptions import (
    CollectionSkippedError,
)
from freelance_aggregator.sources.recovery import (
    recover_stale_source_runs,
)
from freelance_aggregator.sources.scheduler import get_due_sources
from freelance_aggregator.sources.service import collect_source
from freelance_aggregator.tasks.app import celery_app
from freelance_aggregator.tasks.lifecycle import get_worker_session_factory

logger = logging.getLogger(__name__)


@celery_app.task(
    name="freelance_aggregator.tasks.ingestion.collect_source",
)
def collect_source_task(source_id: str) -> None:
    session_factory = get_worker_session_factory()

    try:
        result = collect_source(
            session_factory=session_factory,
            source_id=UUID(source_id),
        )
    except CollectionSkippedError:
        logger.info(
            "Source collection completed: source_id=%s, collected_count=%d",
            source_id,
            len(result.opportunities),
        )
        return


@celery_app.task(
    name="freelance_aggregator.tasks.ingestion.schedule_sources",
)
def schedule_sources() -> None:
    session_factory = get_worker_session_factory()
    recover_stale_source_runs(
        session_factory=session_factory,
        hard_time_limit=get_settings().celery_task_time_limit,
    )

    with session_factory() as session:
        sources = get_due_sources(
            session,
            datetime.now(UTC),
        )

        source_ids = [
            str(source.id) for source in sources if source.type == SourceType.SYNTHETIC
        ]

    for source_id in source_ids:
        collect_source_task.delay(source_id)

    logger.info(
        "Source scheduling completed: scheduled_count=%d",
        len(source_ids),
    )
