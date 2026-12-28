"""Shared pytest fixtures."""

import os
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from freelance_aggregator.api.app import create_app
from freelance_aggregator.core.config import Settings, get_settings


@pytest.fixture
def isolate_settings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[None]:
    """Isolate settings from the local environment."""
    field_names = {name.upper() for name in Settings.model_fields}

    for name in tuple(os.environ):
        if name.upper() in field_names:
            monkeypatch.delenv(name, raising=False)

    monkeypatch.chdir(tmp_path)
    get_settings.cache_clear()

    try:
        yield
    finally:
        get_settings.cache_clear()


@pytest.fixture
def client():
    app = create_app(Settings())

    with patch("freelance_aggregator.api.app.configure_logging"):
        with TestClient(app) as test_client:
            yield test_client
