import httpx
import pytest

from freelance_aggregator.sources.adapters import html
from freelance_aggregator.sources.adapters.html import (
    HTMLAdapter,
    HTMLConfig,
    parse_response,
)
from freelance_aggregator.sources.adapters.registry import get_adapter
from freelance_aggregator.sources.models import Source

BASE_URL = "https://example.com/freelance/"

CONFIG = {
    "item_selector": ".order",
    "title_selector": ".title",
    "url_selector": ".link",
    "description_selector": ".description",
    "id_attribute": "data-id",
}

HTML_DOCUMENT = """
<div class="order" data-id="123">
    <h2 class="title">Develop <strong>REST API</strong></h2>
    <a class="link" href="/orders/123">View order</a>
    <p class="description">Python developer needed.</p>
</div>

<div class="order">
    <h2 class="title">Develop Telegram Bot</h2>
    <a class="link" href="orders/456">View order</a>
</div>
"""


def test_parse_response() -> None:
    result = parse_response(
        HTML_DOCUMENT,
        HTMLConfig.model_validate(CONFIG),
        BASE_URL,
    )

    assert len(result.opportunities) == 2

    first, second = result.opportunities

    assert first.external_id == "123"
    assert first.title == "Develop REST API"
    assert first.original_url == "https://example.com/orders/123"
    assert first.description == "Python developer needed."
    assert first.published_at is None

    assert second.external_id == ("https://example.com/freelance/orders/456")
    assert second.title == "Develop Telegram Bot"
    assert second.original_url == second.external_id
    assert second.description is None

    assert result.next_cursor is None


def test_empty_response() -> None:
    result = parse_response(
        "<html><body></body></html>",
        HTMLConfig.model_validate(CONFIG),
        BASE_URL,
    )

    assert result.opportunities == []
    assert result.next_cursor is None


def test_optional_config_fields() -> None:
    config = HTMLConfig(
        item_selector=".order",
        title_selector=".title",
        url_selector=".link",
    )

    result = parse_response(
        HTML_DOCUMENT,
        config,
        BASE_URL,
    )

    opportunity = result.opportunities[0]

    assert opportunity.description is None
    assert opportunity.external_id == opportunity.original_url


@pytest.mark.parametrize(
    ("document", "error"),
    [
        (
            '<div class="order"></div>',
            "HTML opportunity title is required.",
        ),
        (
            '<div class="order"><h2 class="title">Order</h2></div>',
            "HTML opportunity URL is required.",
        ),
        (
            """
            <div class="order">
                <h2 class="title">Order</h2>
                <a class="link">View order</a>
            </div>
            """,
            "HTML opportunity URL is required.",
        ),
        (
            """
            <div class="order">
                <h2 class="title">Order</h2>
                <a class="link" href="javascript:void(0)">Link</a>
            </div>
            """,
            "Invalid HTML opportunity URL.",
        ),
    ],
)
def test_invalid_opportunity(
    document: str,
    error: str,
) -> None:
    with pytest.raises(ValueError, match=error):
        parse_response(
            document,
            HTMLConfig.model_validate(CONFIG),
            BASE_URL,
        )


def test_collect(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/freelance/"
        assert request.url.params["limit"] == "20"

        return httpx.Response(
            200,
            text=HTML_DOCUMENT,
        )

    monkeypatch.setattr(
        html,
        "create_http_client",
        lambda **kwargs: httpx.Client(
            transport=httpx.MockTransport(handler),
            **kwargs,
        ),
    )

    source = Source(
        url=BASE_URL,
        config={
            **CONFIG,
            "params": {"limit": "20"},
        },
    )

    result = HTMLAdapter().collect(source)

    assert len(result.opportunities) == 2
    assert result.next_cursor is None
    assert source.cursor is None


@pytest.mark.parametrize("status_code", [403, 429, 500])
def test_http_error(
    monkeypatch: pytest.MonkeyPatch,
    status_code: int,
) -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(status_code))

    monkeypatch.setattr(
        html,
        "create_http_client",
        lambda **kwargs: httpx.Client(
            transport=transport,
            **kwargs,
        ),
    )

    source = Source(
        url=BASE_URL,
        config=CONFIG,
    )

    with pytest.raises(httpx.HTTPStatusError):
        HTMLAdapter().collect(source)


def test_missing_source_url() -> None:
    source = Source(
        url=None,
        config=CONFIG,
    )

    with pytest.raises(ValueError, match="HTML source URL is required"):
        HTMLAdapter().collect(source)


def test_html_adapter_registration() -> None:
    assert isinstance(get_adapter("html"), HTMLAdapter)
