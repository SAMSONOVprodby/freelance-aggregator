"""Tests for Celery infrastructure."""

from unittest.mock import patch

import pytest
from pydantic import ValidationError

from freelance_aggregator.core.config import Settings
from freelance_aggregator.tasks import lifecycle
from freelance_aggregator.tasks.app import create_celery_app

pytestmark = pytest.mark.usefixtures("isolate_settings")


@pytest.fixture
def clean_worker_database():
    lifecycle.shutdown_worker_database()

    try:
        yield
    finally:
        lifecycle.shutdown_worker_database()


def test_default_redis_url() -> None:
    assert Settings().redis_url == "redis://127.0.0.1:6379/0"


def test_custom_redis_url() -> None:
    settings = Settings(
        redis_host="redis",
        redis_port=6380,
        redis_db=2,
    )

    assert settings.redis_url == "redis://redis:6380/2"


def test_redis_url_with_password() -> None:
    settings = Settings(redis_password="test_password")

    assert settings.redis_url == "redis://:test_password@127.0.0.1:6379/0"


def test_redis_password_encoding() -> None:
    settings = Settings(redis_password="test@:/#%")

    assert settings.redis_url == "redis://:test%40%3A%2F%23%25@127.0.0.1:6379/0"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("redis_host", ""),
        ("redis_port", 0),
        ("redis_port", 65536),
        ("redis_db", -1),
        ("celery_worker_concurrency", 0),
        ("celery_task_soft_time_limit", 0),
        ("celery_task_time_limit", 0),
        ("celery_worker_prefetch_multiplier", 0),
        ("celery_broker_visibility_timeout", 0),
    ],
)
def test_invalid_celery_settings(
    field: str,
    value: int | str,
) -> None:
    with pytest.raises(ValidationError):
        Settings(**{field: value})


def test_invalid_task_time_limits() -> None:
    with pytest.raises(
        ValidationError,
        match="Celery soft time limit must be less than hard time limit",
    ):
        Settings(
            celery_task_soft_time_limit=300,
            celery_task_time_limit=300,
        )


def test_invalid_visibility_timeout() -> None:
    with pytest.raises(
        ValidationError,
        match="Celery visibility timeout must exceed task time limit",
    ):
        Settings(celery_broker_visibility_timeout=300)


def test_celery_uses_configured_broker() -> None:
    settings = Settings(redis_host="custom-redis")
    app = create_celery_app(settings)

    try:
        assert app.conf.broker_url == settings.redis_url
        assert app.conf.result_backend is None
        assert app.conf.task_ignore_result is True
    finally:
        app.close()


def test_celery_uses_configured_worker_settings() -> None:
    settings = Settings(
        celery_worker_concurrency=3,
        celery_worker_prefetch_multiplier=2,
        celery_task_soft_time_limit=100,
        celery_task_time_limit=120,
        celery_broker_visibility_timeout=600,
    )

    app = create_celery_app(settings)

    try:
        assert app.conf.worker_concurrency == 3
        assert app.conf.worker_prefetch_multiplier == 2
        assert app.conf.task_soft_time_limit == 100
        assert app.conf.task_time_limit == 120
        assert app.conf.broker_transport_options["visibility_timeout"] == 600
    finally:
        app.close()


@pytest.mark.parametrize(
    "queue_name",
    ["ingestion", "processing", "delivery"],
)
def test_task_routing(queue_name: str) -> None:
    app = create_celery_app(Settings())

    try:
        route = app.amqp.router.route(
            {},
            f"freelance_aggregator.tasks.{queue_name}.example",
        )

        assert route["queue"].name == queue_name
    finally:
        app.close()


def test_default_task_routing() -> None:
    app = create_celery_app(Settings())

    try:
        route = app.amqp.router.route(
            {},
            "freelance_aggregator.tasks.example",
        )

        assert route["queue"].name == "processing"
    finally:
        app.close()


def test_worker_database_requires_initialization(
    clean_worker_database,
) -> None:
    with pytest.raises(
        RuntimeError,
        match="Worker database is not initialized",
    ):
        lifecycle.get_worker_session_factory()


def test_worker_database_initialization(
    clean_worker_database,
) -> None:
    lifecycle.initialize_worker_database()

    factory = lifecycle.get_worker_session_factory()

    with factory() as first, factory() as second:
        assert first is not second
        assert first.bind is second.bind


def test_worker_database_initialization_is_idempotent(
    clean_worker_database,
) -> None:
    lifecycle.initialize_worker_database()
    first = lifecycle.get_worker_session_factory()

    lifecycle.initialize_worker_database()
    second = lifecycle.get_worker_session_factory()

    assert first is second


def test_worker_database_shutdown_disposes_engine(
    clean_worker_database,
) -> None:
    lifecycle.initialize_worker_database()

    factory = lifecycle.get_worker_session_factory()

    with factory() as session:
        engine = session.bind

    assert engine is not None

    with patch.object(engine, "dispose") as dispose:
        lifecycle.shutdown_worker_database()

        dispose.assert_called_once_with()

    with pytest.raises(
        RuntimeError,
        match="Worker database is not initialized",
    ):
        lifecycle.get_worker_session_factory()


def test_worker_database_shutdown_is_idempotent(
    clean_worker_database,
) -> None:
    lifecycle.initialize_worker_database()

    lifecycle.shutdown_worker_database()
    lifecycle.shutdown_worker_database()

    with pytest.raises(RuntimeError):
        lifecycle.get_worker_session_factory()


def test_unknown_queue_is_rejected() -> None:
    from celery.exceptions import QueueNotFound

    app = create_celery_app(Settings())

    try:
        with pytest.raises(QueueNotFound):
            app.amqp.router.route(
                {"queue": "unknown_queue"},
                "freelance_aggregator.tasks.example",
            )
    finally:
        app.close()


def test_worker_database_initialization_failure(
    clean_worker_database,
) -> None:
    with (
        patch.object(
            lifecycle,
            "create_sync_engine",
        ) as create_engine,
        patch.object(
            lifecycle,
            "create_sync_session_factory",
            side_effect=RuntimeError("Factory initialization failed"),
        ),
    ):
        engine = create_engine.return_value

        with pytest.raises(
            RuntimeError,
            match="Factory initialization failed",
        ):
            lifecycle.initialize_worker_database()

        engine.dispose.assert_called_once_with()

    with pytest.raises(
        RuntimeError,
        match="Worker database is not initialized",
    ):
        lifecycle.get_worker_session_factory()

    lifecycle.initialize_worker_database()

    assert lifecycle.get_worker_session_factory() is not None
