from typing import Any

from pydantic import BaseModel, Field

from freelance_aggregator.sources.http import create_http_client
from freelance_aggregator.sources.models import Source
from freelance_aggregator.sources.schemas import (
    CollectionResult,
    RawOpportunity,
)


class APIConfig(BaseModel):
    timeout: float = Field(default=10.0, gt=0, le=60)
    params: dict[str, str] = Field(default_factory=dict)

    items_key: str = "items"
    cursor_key: str = "next_cursor"
    cursor_param: str = "cursor"

    id_field: str = "id"
    title_field: str = "title"
    url_field: str = "url"
    description_field: str = "description"
    published_at_field: str = "published_at"


def parse_opportunity(
    item: dict[str, Any],
    config: APIConfig,
) -> RawOpportunity:

    external_id = item[config.id_field]

    if type(external_id) not in (str, int):
        raise ValueError("API opportunity ID must be a string or integer.")

    return RawOpportunity.model_validate(
        {
            "external_id": str(external_id),
            "title": item[config.title_field],
            "original_url": item[config.url_field],
            "description": item.get(config.description_field),
            "published_at": item.get(config.published_at_field),
        }
    )


def parse_response(
    payload: dict[str, Any],
    config: APIConfig,
) -> CollectionResult:
    items = payload[config.items_key]

    if not isinstance(items, list):
        raise ValueError("API response items must be a list.")

    if not all(isinstance(item, dict) for item in items):
        raise ValueError("API response items must contain JSON objects.")

    opportunities = [parse_opportunity(item, config) for item in items]

    next_cursor = payload.get(config.cursor_key)
    if next_cursor is not None and type(next_cursor) not in (str, int):
        raise ValueError("API cursor must be a string or integer.")

    return CollectionResult(
        opportunities=opportunities,
        next_cursor=(str(next_cursor) if next_cursor is not None else None),
    )


class APIAdapter:
    def collect(self, source: Source) -> CollectionResult:
        config = APIConfig.model_validate(source.config)

        if not source.url:
            raise ValueError("API source URL is required")

        params = config.params.copy()

        if source.cursor is not None:
            params[config.cursor_param] = source.cursor

        with create_http_client(timeout=config.timeout) as client:
            response = client.get(source.url, params=params)
            response.raise_for_status()

            payload = response.json()

        if not isinstance(payload, dict):
            raise ValueError("API response must be a JSON object.")

        return parse_response(payload, config)
