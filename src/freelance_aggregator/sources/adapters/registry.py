from freelance_aggregator.sources.adapters.base import SourceAdapter
from freelance_aggregator.sources.adapters.synthetic import SyntheticAdapter

_ADAPTERS: dict[str, type[SourceAdapter]] = {
    "synthetic": SyntheticAdapter,
}


def get_adapter(adapter_key: str) -> SourceAdapter:
    adapter_class = _ADAPTERS.get(adapter_key)

    if adapter_class is None:
        raise ValueError(f"Unknown source adapter: {adapter_key}")

    return adapter_class()
