from unittest.mock import MagicMock
from uuid import uuid4

from freelance_aggregator.sources.enums import SourceType
from freelance_aggregator.sources.models import Source
from freelance_aggregator.sources.schemas import CollectionResult
from freelance_aggregator.tasks import ingestion
from freelance_aggregator.tasks.app import celery_app


def test_collect_source_task(monkeypatch):
    source_id = uuid4()
    session_factory = MagicMock()

    collect = MagicMock(
        return_value=CollectionResult(
            opportunities=[],
        )
    )

    monkeypatch.setattr(
        ingestion,
        "get_worker_session_factory",
        lambda: session_factory,
    )
    monkeypatch.setattr(
        ingestion,
        "collect_source",
        collect,
    )

    ingestion.collect_source_task.run(str(source_id))

    collect.assert_called_once_with(
        session_factory=session_factory,
        source_id=source_id,
    )


def test_schedule_sources(monkeypatch):
    sources = [
        Source(
            id=uuid4(),
            type=SourceType.SYNTHETIC,
        ),
        Source(
            id=uuid4(),
            type=SourceType.SYNTHETIC,
        ),
        Source(
            id=uuid4(),
            type=SourceType.TELEGRAM,
        ),
    ]

    session_factory = MagicMock()
    get_sources = MagicMock(return_value=sources)
    delay = MagicMock()

    monkeypatch.setattr(
        ingestion,
        "get_worker_session_factory",
        lambda: session_factory,
    )
    monkeypatch.setattr(
        ingestion,
        "get_due_sources",
        get_sources,
    )
    monkeypatch.setattr(
        ingestion.collect_source_task,
        "delay",
        delay,
    )

    monkeypatch.setattr(
        ingestion,
        "recover_stale_source_runs",
        MagicMock(),
    )

    ingestion.schedule_sources.run()

    get_sources.assert_called_once()

    assert delay.call_count == 2

    delay.assert_any_call(str(sources[0].id))
    delay.assert_any_call(str(sources[1].id))


def test_schedule_without_sources(monkeypatch):
    session_factory = MagicMock()
    delay = MagicMock()

    monkeypatch.setattr(
        ingestion,
        "get_worker_session_factory",
        lambda: session_factory,
    )
    monkeypatch.setattr(
        ingestion,
        "get_due_sources",
        MagicMock(return_value=[]),
    )
    monkeypatch.setattr(
        ingestion.collect_source_task,
        "delay",
        delay,
    )

    monkeypatch.setattr(
        ingestion,
        "recover_stale_source_runs",
        MagicMock(),
    )

    ingestion.schedule_sources.run()

    delay.assert_not_called()


def test_ingestion_tasks_registered():
    assert "freelance_aggregator.tasks.ingestion.collect_source" in celery_app.tasks

    assert "freelance_aggregator.tasks.ingestion.schedule_sources" in celery_app.tasks


def test_ingestion_beat_schedule():
    schedule = celery_app.conf.beat_schedule["schedule-due-sources"]

    assert schedule["task"] == ("freelance_aggregator.tasks.ingestion.schedule_sources")
    assert schedule["schedule"] == 30.0
