"""Tests for database infrastructure."""

import asyncio

import pytest
from pydantic import ValidationError

from freelance_aggregator.core.config import Environment, Settings
from freelance_aggregator.db.engine import (
    create_async_engine,
    create_sync_engine,
)
from freelance_aggregator.db.session import (
    create_async_session_factory,
    create_sync_session_factory,
)

pytestmark = pytest.mark.usefixtures("isolate_settings")


def test_database_url() -> None:
    settings = Settings(
        postgres_host="localhost",
        postgres_port=5433,
        postgres_db="test_db",
        postgres_user="test_user",
        postgres_password="test_password",
    )

    url = settings.database_url

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "localhost"
    assert url.port == 5433
    assert url.database == "test_db"
    assert url.username == "test_user"
    assert url.password == "test_password"


def test_database_url_preserves_special_characters() -> None:
    password = "test@password:/#%"

    settings = Settings(postgres_password=password)

    assert settings.database_url.password == password
    assert password not in str(settings.database_url)
    assert password not in repr(settings)


def test_postgres_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("POSTGRES_HOST", "database")
    monkeypatch.setenv("POSTGRES_PORT", "5433")
    monkeypatch.setenv("POSTGRES_DB", "test_db")
    monkeypatch.setenv("POSTGRES_USER", "test_user")
    monkeypatch.setenv("POSTGRES_PASSWORD", "test_password")

    settings = Settings()

    assert settings.postgres_host == "database"
    assert settings.postgres_port == 5433
    assert settings.postgres_db == "test_db"
    assert settings.postgres_user == "test_user"
    assert settings.postgres_password.get_secret_value() == "test_password"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("postgres_port", 0),
        ("postgres_port", 65536),
        ("postgres_host", ""),
        ("postgres_db", ""),
        ("postgres_user", ""),
        ("db_pool_size", 0),
        ("db_max_overflow", -1),
        ("db_pool_timeout", 0),
        ("db_pool_recycle", 0),
    ],
)
def test_invalid_database_settings(
    field: str,
    value: int | str,
) -> None:
    with pytest.raises(ValidationError):
        Settings(**{field: value})


def test_production_requires_postgres_password() -> None:
    with pytest.raises(
        ValidationError,
        match="PostgreSQL password must be configured in production",
    ):
        Settings(
            environment=Environment.PRODUCTION,
            postgres_password="",
        )


def test_sync_session_factory() -> None:
    engine = create_sync_engine(Settings())

    try:
        factory = create_sync_session_factory(engine)

        with factory() as first, factory() as second:
            assert first is not second
            assert first.bind is engine
            assert first.autoflush is False
            assert first.expire_on_commit is False
    finally:
        engine.dispose()


def test_async_session_factory() -> None:
    async def run() -> None:
        engine = create_async_engine(Settings())

        try:
            factory = create_async_session_factory(engine)

            async with factory() as first, factory() as second:
                assert first is not second
                assert first.bind is engine
                assert first.autoflush is False
                assert first.sync_session.expire_on_commit is False
        finally:
            await engine.dispose()

    asyncio.run(run())


def test_sync_engine_pool_configuration() -> None:
    settings = Settings(
        db_pool_size=3,
        db_max_overflow=2,
        db_pool_timeout=15,
        db_pool_recycle=900,
    )

    engine = create_sync_engine(settings)

    try:
        assert engine.pool.size() == 3
        assert engine.pool.timeout() == 15
        assert engine.url == settings.database_url
        assert engine.echo is False
    finally:
        engine.dispose()


def test_async_engine_pool_configuration() -> None:
    async def run() -> None:
        settings = Settings(
            db_pool_size=3,
            db_max_overflow=2,
            db_pool_timeout=15,
            db_pool_recycle=900,
        )

        engine = create_async_engine(settings)

        try:
            assert engine.pool.size() == 3
            assert engine.pool.timeout() == 15
            assert engine.url == settings.database_url
            assert engine.echo is False
        finally:
            await engine.dispose()

    asyncio.run(run())


def test_production_requires_explicit_postgres_password() -> None:
    with pytest.raises(
        ValidationError,
        match="PostgreSQL password must be configured in production",
    ):
        Settings(environment=Environment.PRODUCTION)
