"""Shared pytest fixtures."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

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
