from freelance_aggregator.sources.adapters.base import SourceAdapter

_ADAPTERS: dict[str, type[SourceAdapter]] = {}


def get_adapter(adapter_key: str) -> SourceAdapter:
    adapter_class = _ADAPTERS.get(adapter_key)

    if adapter_class is None:
        raise ValueError(f"Unknown source adapter: {adapter_key}")

    return adapter_class()
