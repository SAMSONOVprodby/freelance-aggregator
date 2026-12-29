from datetime import UTC, datetime

from pydantic import BaseModel, Field

from freelance_aggregator.sources.models import Source
from freelance_aggregator.sources.schemas import (
    CollectionResult,
    RawOpportunity,
)


class SyntheticConfig(BaseModel):
    batch_size: int = Field(default=5, ge=1, le=100)


class SyntheticAdapter:
    def collect(self, source: Source) -> CollectionResult:
        config = SyntheticConfig.model_validate(source.config)

        last_id = int(source.cursor) if source.cursor is not None else 0

        if last_id < 0:
            raise ValueError("Synthetic cursor must be non-negative.")

        start_id = last_id + 1
        end_id = last_id + config.batch_size

        opportunities = [
            RawOpportunity(
                external_id=str(index),
                title=f"Synthetic opportunity {index}",
                original_url=f"https://example.com/orders/{index}",
                description="Synthetic freelance opportunity.",
                published_at=datetime.now(UTC),
            )
            for index in range(start_id, end_id + 1)
        ]

        return CollectionResult(opportunities=opportunities, next_cursor=str(end_id))
