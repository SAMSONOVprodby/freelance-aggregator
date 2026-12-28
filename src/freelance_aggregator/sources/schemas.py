from datetime import datetime

from pydantic import BaseModel


class RawOpportunity(BaseModel):
    external_id: str
    title: str
    original_url: str
    description: str | None = None
    published_at: datetime | None = None


class CollectionResult(BaseModel):
    opportunities: list[RawOpportunity]
    next_cursor: str | None = None
