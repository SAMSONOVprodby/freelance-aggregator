from freelance_aggregator.sources.adapters.api import APIAdapter
from freelance_aggregator.sources.adapters.base import SourceAdapter
from freelance_aggregator.sources.adapters.html import HTMLAdapter
from freelance_aggregator.sources.adapters.synthetic import SyntheticAdapter
from freelance_aggregator.sources.adapters.telegram import TelegramAdapter

_ADAPTERS: dict[str, type[SourceAdapter]] = {
    "synthetic": SyntheticAdapter,
    "api": APIAdapter,
    "html": HTMLAdapter,
    "telegram": TelegramAdapter,
}


def get_adapter(adapter_key: str) -> SourceAdapter:
    adapter_class = _ADAPTERS.get(adapter_key)

    if adapter_class is None:
        raise ValueError(f"Unknown source adapter: {adapter_key}")

    return adapter_class()
