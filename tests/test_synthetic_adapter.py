import pytest
from pydantic import ValidationError

from freelance_aggregator.sources.adapters.registry import get_adapter
from freelance_aggregator.sources.adapters.synthetic import SyntheticAdapter
from freelance_aggregator.sources.models import Source


def test_default_batch_size() -> None:
    source = Source(config={}, cursor=None)

    result = SyntheticAdapter().collect(source)

    assert len(result.opportunities) == 5
    assert result.next_cursor == "5"


def test_custom_batch_size() -> None:
    source = Source(
        config={"batch_size": 10},
        cursor=None,
    )

    result = SyntheticAdapter().collect(source)

    assert len(result.opportunities) == 10
    assert result.next_cursor == "10"


def test_sequential_collection() -> None:
    source = Source(
        config={"batch_size": 3},
        cursor=None,
    )
    adapter = SyntheticAdapter()

    first = adapter.collect(source)

    assert source.cursor is None
    assert first.next_cursor == "3"
    assert [item.external_id for item in first.opportunities] == ["1", "2", "3"]

    source.cursor = first.next_cursor

    second = adapter.collect(source)

    assert source.cursor == "3"
    assert second.next_cursor == "6"
    assert [item.external_id for item in second.opportunities] == ["4", "5", "6"]


@pytest.mark.parametrize("batch_size", [0, -1, 101, "invalid"])
def test_invalid_batch_size(batch_size: int | str) -> None:
    source = Source(
        config={"batch_size": batch_size},
        cursor=None,
    )

    with pytest.raises(ValidationError):
        SyntheticAdapter().collect(source)


@pytest.mark.parametrize("cursor", ["-1", "invalid", "1.5"])
def test_invalid_cursor(cursor: str) -> None:
    source = Source(config={}, cursor=cursor)

    with pytest.raises(ValueError):
        SyntheticAdapter().collect(source)


def test_synthetic_adapter_registration() -> None:
    assert isinstance(get_adapter("synthetic"), SyntheticAdapter)
