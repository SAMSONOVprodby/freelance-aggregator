"""Tests for application health checks."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from redis.exceptions import RedisError
from sqlalchemy.exc import SQLAlchemyError

from freelance_aggregator.api.app import create_app
from freelance_aggregator.api.health import (
    check_postgres,
    check_redis,
)
from freelance_aggregator.core.config import Environment, Settings

pytestmark = pytest.mark.usefixtures("isolate_settings")


def test_invalid_health_check_timeout() -> None:
    with pytest.raises(ValidationError):
        Settings(health_check_timeout=0)


def test_liveness(client: TestClient) -> None:
    with (
        patch(
            "freelance_aggregator.api.health.check_postgres",
            new_callable=AsyncMock,
        ) as postgres,
        patch(
            "freelance_aggregator.api.health.check_redis",
            new_callable=AsyncMock,
        ) as redis,
    ):
        response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

    postgres.assert_not_awaited()
    redis.assert_not_awaited()


@pytest.mark.parametrize(
    ("postgres_ok", "redis_ok", "expected_status"),
    [
        (True, True, 200),
        (True, False, 503),
        (False, True, 503),
        (False, False, 503),
    ],
)
def test_readiness(
    client: TestClient,
    postgres_ok: bool,
    redis_ok: bool,
    expected_status: int,
) -> None:
    with (
        patch(
            "freelance_aggregator.api.health.check_postgres",
            new_callable=AsyncMock,
            return_value=postgres_ok,
        ) as postgres,
        patch(
            "freelance_aggregator.api.health.check_redis",
            new_callable=AsyncMock,
            return_value=redis_ok,
        ) as redis,
    ):
        response = client.get("/health/ready")

    assert response.status_code == expected_status

    assert response.json() == {
        "status": ("ok" if postgres_ok and redis_ok else "unavailable"),
        "checks": {
            "postgres": "ok" if postgres_ok else "unavailable",
            "redis": "ok" if redis_ok else "unavailable",
        },
    }

    postgres.assert_awaited_once()
    redis.assert_awaited_once()


def test_postgres_health_check_success() -> None:
    engine = MagicMock()
    connection = AsyncMock()

    engine.connect.return_value.__aenter__.return_value = connection

    result = MagicMock()
    result.scalar.return_value = 1
    connection.execute.return_value = result

    assert asyncio.run(check_postgres(engine, 1.0)) is True

    connection.execute.assert_awaited_once()


def test_postgres_health_check_failure() -> None:
    engine = MagicMock()

    engine.connect.side_effect = SQLAlchemyError("Connection failed")

    assert asyncio.run(check_postgres(engine, 1.0)) is False


def test_redis_health_check_success() -> None:
    redis = AsyncMock()
    redis.ping.return_value = True

    assert asyncio.run(check_redis(redis, 1.0)) is True

    redis.ping.assert_awaited_once()


def test_redis_health_check_failure() -> None:
    redis = AsyncMock()
    redis.ping.side_effect = RedisError("Connection failed")

    assert asyncio.run(check_redis(redis, 1.0)) is False


def test_redis_health_check_timeout() -> None:
    async def slow_ping() -> bool:
        await asyncio.sleep(10)
        return True

    redis = AsyncMock()
    redis.ping.side_effect = slow_ping

    assert asyncio.run(check_redis(redis, 0.01)) is False


def test_postgres_health_check_timeout() -> None:
    async def slow_execute(*args, **kwargs):
        await asyncio.sleep(10)

    engine = MagicMock()
    connection = AsyncMock()

    engine.connect.return_value.__aenter__.return_value = connection

    connection.execute.side_effect = slow_execute

    assert asyncio.run(check_postgres(engine, 0.01)) is False


def test_documentation_enabled_in_development() -> None:
    app = create_app(Settings(environment=Environment.DEVELOPMENT))

    assert app.docs_url == "/docs"
    assert app.redoc_url == "/redoc"
    assert app.openapi_url == "/openapi.json"


def test_documentation_disabled_in_production() -> None:
    app = create_app(
        Settings(
            environment=Environment.PRODUCTION,
            postgres_password="test_password",
        )
    )

    assert app.docs_url is None
    assert app.redoc_url is None
    assert app.openapi_url is None


def test_application_releases_resources() -> None:
    engine = MagicMock()
    engine.dispose = AsyncMock()

    redis = AsyncMock()

    with (
        patch(
            "freelance_aggregator.api.app.create_async_engine",
            return_value=engine,
        ),
        patch(
            "freelance_aggregator.api.app.redis.asyncio.Redis.from_url",
            return_value=redis,
        ),
        patch("freelance_aggregator.api.app.configure_logging"),
    ):
        app = create_app(Settings())

        with TestClient(app):
            assert app.state.engine is engine
            assert app.state.redis_client is redis

        engine.dispose.assert_awaited_once()
        redis.aclose.assert_awaited_once()


def test_application_releases_engine_on_startup_failure() -> None:
    engine = MagicMock()
    engine.dispose = AsyncMock()

    with (
        patch(
            "freelance_aggregator.api.app.create_async_engine",
            return_value=engine,
        ),
        patch(
            "freelance_aggregator.api.app.redis.asyncio.Redis.from_url",
            side_effect=RuntimeError("Redis initialization failed"),
        ),
        patch("freelance_aggregator.api.app.configure_logging"),
    ):
        app = create_app(Settings())

        with pytest.raises(
            RuntimeError,
            match="Redis initialization failed",
        ):
            with TestClient(app):
                pass

        engine.dispose.assert_awaited_once()


def test_application_session_factory_initialization() -> None:
    engine = MagicMock()
    engine.dispose = AsyncMock()

    with (
        patch(
            "freelance_aggregator.api.app.create_async_engine",
            return_value=engine,
        ),
        patch(
            "freelance_aggregator.api.app.create_async_session_factory"
        ) as create_factory,
        patch(
            "freelance_aggregator.api.app.redis.asyncio.Redis.from_url",
            return_value=AsyncMock(),
        ),
        patch("freelance_aggregator.api.app.configure_logging"),
    ):
        app = create_app(Settings())

        with TestClient(app):
            create_factory.assert_called_once_with(engine)

            assert app.state.session_factory is create_factory.return_value


def test_application_releases_engine_on_shutdown_failure() -> None:
    engine = MagicMock()
    engine.dispose = AsyncMock()

    redis = AsyncMock()
    redis.aclose.side_effect = RuntimeError("Redis shutdown failed")

    with (
        patch(
            "freelance_aggregator.api.app.create_async_engine",
            return_value=engine,
        ),
        patch(
            "freelance_aggregator.api.app.redis.asyncio.Redis.from_url",
            return_value=redis,
        ),
        patch("freelance_aggregator.api.app.configure_logging"),
    ):
        app = create_app(Settings())

        with pytest.raises(
            RuntimeError,
            match="Redis shutdown failed",
        ):
            with TestClient(app):
                pass

        redis.aclose.assert_awaited_once()
        engine.dispose.assert_awaited_once()


def test_readiness_uses_configured_timeout() -> None:
    settings = Settings(health_check_timeout=1.5)
    app = create_app(settings)

    with (
        patch("freelance_aggregator.api.app.configure_logging"),
        patch(
            "freelance_aggregator.api.health.check_postgres",
            new_callable=AsyncMock,
            return_value=True,
        ) as postgres,
        patch(
            "freelance_aggregator.api.health.check_redis",
            new_callable=AsyncMock,
            return_value=True,
        ) as redis,
    ):
        with TestClient(app) as client:
            response = client.get("/health/ready")

            assert response.status_code == 200

            postgres.assert_awaited_once_with(
                app.state.engine,
                1.5,
            )
            redis.assert_awaited_once_with(
                app.state.redis_client,
                1.5,
            )


def test_application_configures_logging() -> None:
    settings = Settings(log_level="WARNING")
    app = create_app(settings)

    with patch("freelance_aggregator.api.app.configure_logging") as configure:
        with TestClient(app):
            configure.assert_called_once_with(settings)
