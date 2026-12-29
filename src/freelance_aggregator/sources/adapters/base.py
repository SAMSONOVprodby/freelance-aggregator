from typing import Protocol

from freelance_aggregator.sources.models import Source
from freelance_aggregator.sources.schemas import CollectionResult


class SourceAdapter(Protocol):
    def collect(self, source: Source) -> CollectionResult: ...
