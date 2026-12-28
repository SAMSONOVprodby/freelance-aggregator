"""Tests for application logging configuration."""

from unittest.mock import patch

import pytest

from freelance_aggregator.core.config import Settings
from freelance_aggregator.core.logging import configure_logging

pytestmark = pytest.mark.usefixtures("isolate_settings")


@pytest.mark.parametrize(
    "level",
    ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
)
def test_logging_uses_configured_level(level: str) -> None:
    with patch("freelance_aggregator.core.logging.dictConfig") as configure:
        configure_logging(Settings(log_level=level))

        configure.assert_called_once()

        config = configure.call_args.args[0]

        assert config["root"]["level"] == level
        assert config["disable_existing_loggers"] is False
