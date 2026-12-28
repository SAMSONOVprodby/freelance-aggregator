from celery.signals import setup_logging, worker_process_init, worker_process_shutdown
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from freelance_aggregator.core.config import get_settings
from freelance_aggregator.core.logging import configure_logging
from freelance_aggregator.db.engine import create_sync_engine
from freelance_aggregator.db.session import create_sync_session_factory

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def initialize_worker_database() -> None:
    global _engine, _session_factory

    if _engine is not None:
        return

    engine = create_sync_engine(get_settings())
    try:
        factory = create_sync_session_factory(engine)
    except Exception:
        engine.dispose()
        raise

    _engine = engine
    _session_factory = factory


def shutdown_worker_database() -> None:
    global _engine, _session_factory

    engine = _engine
    _engine = None
    _session_factory = None
    if engine is not None:
        engine.dispose()


def get_worker_session_factory() -> sessionmaker[Session]:
    if _session_factory is None:
        raise RuntimeError("Worker database is not initialized.")
    return _session_factory


@worker_process_init.connect
def _on_worker_process_init(**kwargs: object) -> None:
    initialize_worker_database()


@worker_process_shutdown.connect
def _on_worker_process_shutdown(**kwargs: object) -> None:
    shutdown_worker_database()


@setup_logging.connect
def _setup_logging(**kwargs: object) -> None:
    configure_logging(get_settings())
