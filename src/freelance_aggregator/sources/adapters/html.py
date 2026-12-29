from urllib.parse import urljoin, urlsplit

from pydantic import BaseModel, Field
from selectolax.lexbor import LexborHTMLParser, LexborNode

from freelance_aggregator.sources.http import create_http_client
from freelance_aggregator.sources.models import Source
from freelance_aggregator.sources.schemas import (
    CollectionResult,
    RawOpportunity,
)


class HTMLConfig(BaseModel):
    timeout: float = Field(default=10.0, gt=0, le=60)
    params: dict[str, str] = Field(default_factory=dict)

    item_selector: str = Field(min_length=1)
    title_selector: str = Field(min_length=1)
    url_selector: str = Field(min_length=1)

    description_selector: str | None = None

    id_attribute: str | None = None
    url_attribute: str = "href"


def extract_text(
    node: LexborNode,
    selector: str,
) -> str | None:
    element = node.css_first(selector)

    if element is None:
        return None

    return element.text(separator=" ", strip=True) or None


def extract_attribute(
    node: LexborNode,
    selector: str,
    attribute: str,
) -> str | None:
    element = node.css_first(selector)

    if element is None:
        return None

    value = element.attributes.get(attribute)

    return value.strip() or None if value else None


def parse_items(
    html: str,
    config: HTMLConfig,
) -> list[LexborNode]:
    document = LexborHTMLParser(html)

    return document.css(config.item_selector)


def parse_opportunity(
    node: LexborNode,
    config: HTMLConfig,
    base_url: str,
) -> RawOpportunity:
    title = extract_text(node, config.title_selector)

    if not title:
        raise ValueError("HTML opportunity title is required.")

    url = extract_attribute(
        node,
        config.url_selector,
        config.url_attribute,
    )

    if not url:
        raise ValueError("HTML opportunity URL is required.")

    original_url = urljoin(base_url, url)

    parsed_url = urlsplit(original_url)

    if parsed_url.scheme not in ("http", "https") or not parsed_url.hostname:
        raise ValueError("Invalid HTML opportunity URL.")

    external_id = None

    if config.id_attribute is not None:
        external_id = node.attributes.get(config.id_attribute)

    description = None

    if config.description_selector is not None:
        description = extract_text(
            node,
            config.description_selector,
        )

    return RawOpportunity(
        external_id=(external_id or "").strip() or original_url,
        title=title,
        original_url=original_url,
        description=description,
    )


def parse_response(
    html: str,
    config: HTMLConfig,
    base_url: str,
) -> CollectionResult:
    items = parse_items(html, config)

    opportunities = [parse_opportunity(node, config, base_url) for node in items]

    return CollectionResult(
        opportunities=opportunities,
    )


class HTMLAdapter:
    def collect(self, source: Source) -> CollectionResult:
        config = HTMLConfig.model_validate(source.config)

        if not source.url:
            raise ValueError("HTML source URL is required.")

        with create_http_client(timeout=config.timeout) as client:
            response = client.get(
                source.url,
                params=config.params,
            )
            response.raise_for_status()

            return parse_response(
                html=response.text, config=config, base_url=str(response.url)
            )
