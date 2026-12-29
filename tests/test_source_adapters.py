import pytest

from freelance_aggregator.sources.adapters import registry
from freelance_aggregator.sources.adapters.registry import get_adapter
from freelance_aggregator.sources.models import Source
from freelance_aggregator.sources.schemas import (
    CollectionResult,
    RawOpportunity,
)


class DummyAdapter:
    def collect(self, source: Source) -> CollectionResult:
        return CollectionResult(opportunities=[])


def test_get_registered_adapter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        registry._ADAPTERS,
        "dummy",
        DummyAdapter,
    )

    adapter = get_adapter("dummy")

    assert isinstance(adapter, DummyAdapter)


def test_get_adapter_creates_new_instance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        registry._ADAPTERS,
        "dummy",
        DummyAdapter,
    )

    assert get_adapter("dummy") is not get_adapter("dummy")


def test_get_unknown_adapter() -> None:
    with pytest.raises(
        ValueError,
        match="Unknown source adapter: unknown",
    ):
        get_adapter("unknown")


def test_collection_result_serialization() -> None:
    result = CollectionResult(
        opportunities=[
            RawOpportunity(
                external_id="101",
                title="Develop a REST API",
                original_url="https://example.com/orders/101",
            ),
        ],
        next_cursor="101",
    )

    restored = CollectionResult.model_validate_json(result.model_dump_json())

    assert restored == result
