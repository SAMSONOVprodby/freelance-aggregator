"""Smoke tests for the application package."""

import sys
from importlib import import_module
from importlib.metadata import version
from types import ModuleType


def test_supported_python_version() -> None:
    """Verify that the project uses a supported Python version."""
    assert sys.version_info[:2] == (3, 12)


def test_application_package_is_importable() -> None:
    """Verify that the application package can be imported."""
    package = import_module("freelance_aggregator")

    assert isinstance(package, ModuleType)
    assert package.__name__ == "freelance_aggregator"


def test_application_distribution_is_installed() -> None:
    """Verify that the application distribution is installed."""
    installed_version = version("freelance-aggregator")

    assert installed_version
