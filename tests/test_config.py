"""Tests for application configuration."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from pydantic import ValidationError

from freelance_aggregator.core.config import (
    Environment,
    Settings,
    get_settings,
)


@pytest.fixture(autouse=True)
def isolate_settings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[None]:
    """Isolate settings from the local development environment."""
    for variable in (
        "APP_APP_NAME",
        "APP_ENVIRONMENT",
        "APP_DEBUG",
        "APP_LOG_LEVEL",
    ):
        monkeypatch.delenv(variable, raising=False)

    monkeypatch.chdir(tmp_path)
    get_settings.cache_clear()

    yield

    get_settings.cache_clear()


def test_default_settings() -> None:
    settings = Settings()

    assert settings.app_name == "Freelance Aggregator"
    assert settings.environment == Environment.DEVELOPMENT
    assert settings.debug is False
    assert settings.log_level == "INFO"


def test_settings_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_APP_NAME", "Test Application")
    monkeypatch.setenv("APP_ENVIRONMENT", "testing")
    monkeypatch.setenv("APP_DEBUG", "true")
    monkeypatch.setenv("APP_LOG_LEVEL", "DEBUG")

    settings = Settings()

    assert settings.app_name == "Test Application"
    assert settings.environment == Environment.TESTING
    assert settings.debug is True
    assert settings.log_level == "DEBUG"


def test_settings_from_dotenv(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        "APP_ENVIRONMENT=testing\nAPP_DEBUG=true\nAPP_LOG_LEVEL=WARNING\n",
        encoding="utf-8",
    )

    settings = Settings()

    assert settings.environment == Environment.TESTING
    assert settings.debug is True
    assert settings.log_level == "WARNING"


def test_environment_overrides_dotenv(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / ".env").write_text(
        "APP_LOG_LEVEL=WARNING\n",
        encoding="utf-8",
    )

    monkeypatch.setenv("APP_LOG_LEVEL", "ERROR")

    assert Settings().log_level == "ERROR"


def test_constructor_overrides_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_LOG_LEVEL", "WARNING")

    assert Settings(log_level="ERROR").log_level == "ERROR"


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("APP_ENVIRONMENT", "invalid"),
        ("APP_LOG_LEVEL", "INVALID"),
        ("APP_DEBUG", "invalid"),
    ],
)
def test_invalid_environment_values(
    monkeypatch: pytest.MonkeyPatch,
    variable: str,
    value: str,
) -> None:
    monkeypatch.setenv(variable, value)

    with pytest.raises(ValidationError):
        Settings()


@pytest.mark.parametrize(
    ("environment", "debug"),
    [
        (Environment.DEVELOPMENT, True),
        (Environment.DEVELOPMENT, False),
        (Environment.TESTING, True),
        (Environment.TESTING, False),
        (Environment.PRODUCTION, False),
    ],
)
def test_valid_environment_combinations(
    environment: Environment,
    debug: bool,
) -> None:
    settings = Settings(
        environment=environment,
        debug=debug,
    )

    assert settings.environment == environment
    assert settings.debug is debug


def test_production_rejects_debug_mode() -> None:
    with pytest.raises(
        ValidationError,
        match="Debug mode must be disabled in production",
    ):
        Settings(
            environment=Environment.PRODUCTION,
            debug=True,
        )


def test_unknown_dotenv_variables_are_ignored(
    tmp_path: Path,
) -> None:
    (tmp_path / ".env").write_text(
        "UNRELATED_VARIABLE=value\n",
        encoding="utf-8",
    )

    assert Settings().environment == Environment.DEVELOPMENT


def test_settings_are_immutable() -> None:
    settings = Settings()

    with pytest.raises(ValidationError):
        settings.debug = True


def test_get_settings_returns_cached_instance() -> None:
    assert get_settings() is get_settings()


def test_settings_cache_can_be_cleared(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = get_settings()

    monkeypatch.setenv("APP_LOG_LEVEL", "ERROR")

    assert get_settings() is original

    get_settings.cache_clear()

    updated = get_settings()

    assert updated is not original
    assert updated.log_level == "ERROR"
