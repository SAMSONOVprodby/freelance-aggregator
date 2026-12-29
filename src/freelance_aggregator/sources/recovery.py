from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session, sessionmaker

from freelance_aggregator.sources.exceptions import (
    StaleSourceRunError,
)
from freelance_aggregator.sources.runs import (
    get_stale_source_runs,
)
from freelance_aggregator.sources.service import (
    finalize_collection,
)

RECOVERY_GRACE_PERIOD = 60


def recover_stale_source_runs(
    session_factory: sessionmaker[Session],
    hard_time_limit: int,
) -> None:
    cutoff = datetime.now(UTC) - timedelta(
        seconds=hard_time_limit + RECOVERY_GRACE_PERIOD
    )

    with session_factory() as session:
        runs = get_stale_source_runs(session, cutoff)
        run_ids = [run.id for run in runs]

    for run_id in run_ids:
        finalize_collection(
            session_factory=session_factory,
            run_id=run_id,
            error=StaleSourceRunError("Source run exceeded its recovery threshold."),
        )
