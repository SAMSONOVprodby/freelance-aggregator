import httpx
import pytest

from freelance_aggregator.sources.adapters import api
from freelance_aggregator.sources.adapters.api import (
    APIAdapter,
    APIConfig,
    parse_response,
)
from freelance_aggregator.sources.adapters.registry import get_adapter
from freelance_aggregator.sources.models import Source


def test_parse_default_response() -> None:
    result = parse_response(
        {
            "items": [
                {
                    "id": 123,
                    "title": "Develop REST API",
                    "url": "https://example.com/orders/123",
                }
            ],
            "next_cursor": 456,
        },
        APIConfig(),
    )

    assert len(result.opportunities) == 1

    opportunity = result.opportunities[0]

    assert opportunity.external_id == "123"
    assert opportunity.title == "Develop REST API"
    assert opportunity.original_url == "https://example.com/orders/123"
    assert opportunity.description is None
    assert opportunity.published_at is None
    assert result.next_cursor == "456"


def test_parse_custom_response() -> None:
    config = APIConfig(
        items_key="orders",
        id_field="order_id",
        title_field="name",
        url_field="link",
        cursor_key="next",
    )

    result = parse_response(
        {
            "orders": [
                {
                    "order_id": "abc",
                    "name": "Develop Telegram Bot",
                    "link": "https://example.com/orders/abc",
                }
            ],
            "next": "page_2",
        },
        config,
    )

    assert result.opportunities[0].external_id == "abc"
    assert result.opportunities[0].title == "Develop Telegram Bot"
    assert result.next_cursor == "page_2"


def test_parse_empty_response() -> None:
    result = parse_response(
        {"items": []},
        APIConfig(),
    )

    assert result.opportunities == []
    assert result.next_cursor is None


@pytest.mark.parametrize("items", [{}, None, "invalid", [123]])
def test_invalid_items(items: object) -> None:
    with pytest.raises(ValueError):
        parse_response({"items": items}, APIConfig())


@pytest.mark.parametrize("external_id", [None, {}, [], True])
def test_invalid_external_id(external_id: object) -> None:
    with pytest.raises(ValueError):
        parse_response(
            {
                "items": [
                    {
                        "id": external_id,
                        "title": "Order",
                        "url": "https://example.com/order",
                    }
                ]
            },
            APIConfig(),
        )


@pytest.mark.parametrize("cursor", [{}, [], True])
def test_invalid_cursor(cursor: object) -> None:
    with pytest.raises(ValueError):
        parse_response(
            {"items": [], "next_cursor": cursor},
            APIConfig(),
        )


def test_missing_required_field() -> None:
    with pytest.raises(KeyError):
        parse_response(
            {"items": [{"id": 123}]},
            APIConfig(),
        )


def test_collect(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/orders"
        assert request.url.params["limit"] == "10"
        assert request.url.params["cursor"] == "page_2"

        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": 123,
                        "title": "Develop REST API",
                        "url": "https://example.com/orders/123",
                    }
                ],
                "next_cursor": "page_3",
            },
        )

    monkeypatch.setattr(
        api,
        "create_http_client",
        lambda **kwargs: httpx.Client(
            transport=httpx.MockTransport(handler),
            **kwargs,
        ),
    )

    source = Source(
        url="https://example.com/orders",
        config={"params": {"limit": "10"}},
        cursor="page_2",
    )

    result = APIAdapter().collect(source)

    assert len(result.opportunities) == 1
    assert result.next_cursor == "page_3"
    assert source.cursor == "page_2"
    assert source.config == {"params": {"limit": "10"}}


@pytest.mark.parametrize("status_code", [403, 429, 500])
def test_http_error(
    monkeypatch: pytest.MonkeyPatch,
    status_code: int,
) -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(status_code))

    monkeypatch.setattr(
        api,
        "create_http_client",
        lambda **kwargs: httpx.Client(
            transport=transport,
            **kwargs,
        ),
    )

    source = Source(
        url="https://example.com/orders",
        config={},
    )

    with pytest.raises(httpx.HTTPStatusError):
        APIAdapter().collect(source)


def test_missing_source_url() -> None:
    source = Source(url=None, config={})

    with pytest.raises(ValueError, match="API source URL is required"):
        APIAdapter().collect(source)


def test_api_adapter_registration() -> None:
    assert isinstance(get_adapter("api"), APIAdapter)
