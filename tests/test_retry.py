from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
import pytest
from celery.exceptions import SoftTimeLimitExceeded
from telethon.errors import FloodWaitError

from freelance_aggregator.sources.retry import (
    calculate_retry_delay,
    get_retry_delay,
    is_retryable_error,
    parse_retry_after,
)


@pytest.mark.parametrize(
    ("failure_count", "expected_delay"),
    [
        (1, 30),
        (2, 60),
        (3, 120),
        (4, 240),
        (5, 480),
        (6, 960),
        (7, 1800),
        (100, 1800),
    ],
)
def test_calculate_retry_delay(
    failure_count: int,
    expected_delay: int,
) -> None:
    assert calculate_retry_delay(failure_count) == expected_delay


@pytest.mark.parametrize(
    "error",
    [
        httpx.ConnectError("Connection failed"),
        httpx.ReadTimeout("Request timed out"),
        TimeoutError(),
        ConnectionError(),
        SoftTimeLimitExceeded(),
        FloodWaitError(request=None, capture=60),
    ],
)
def test_retryable_errors(error: Exception) -> None:
    assert is_retryable_error(error)


@pytest.mark.parametrize(
    "error",
    [
        ValueError(),
        TypeError(),
        PermissionError(),
        KeyError(),
    ],
)
def test_non_retryable_errors(error: Exception) -> None:
    assert not is_retryable_error(error)


def make_http_error(
    status_code: int,
    retry_after: str | None = None,
) -> httpx.HTTPStatusError:
    request = httpx.Request("GET", "https://example.com")

    headers = {"Retry-After": retry_after} if retry_after is not None else {}

    response = httpx.Response(
        status_code=status_code,
        request=request,
        headers=headers,
    )

    return httpx.HTTPStatusError(
        "Request failed",
        request=request,
        response=response,
    )


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [
        (400, False),
        (401, False),
        (403, False),
        (404, False),
        (429, True),
        (500, True),
        (502, True),
        (503, True),
        (504, True),
    ],
)
def test_http_error_retryability(
    status_code: int,
    expected: bool,
) -> None:
    error = make_http_error(status_code)

    assert is_retryable_error(error) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("0", 0),
        ("60", 60),
        (" 120 ", 120),
        ("3600", 3600),
        ("invalid", None),
        ("-10", None),
        ("", None),
    ],
)
def test_parse_retry_after(
    value: str,
    expected: int | None,
) -> None:
    assert parse_retry_after(value) == expected


def test_parse_retry_after_http_date() -> None:
    retry_at = datetime.now(UTC) + timedelta(seconds=120)
    value = format_datetime(retry_at, usegmt=True)

    delay = parse_retry_after(value)

    assert delay is not None
    assert 118 <= delay <= 120


def test_retry_delay_for_temporary_error() -> None:
    assert (
        get_retry_delay(
            error=TimeoutError(),
            failure_count=3,
            fetch_interval=300,
        )
        == 120
    )


def test_retry_delay_for_permanent_error() -> None:
    assert (
        get_retry_delay(
            error=ValueError(),
            failure_count=3,
            fetch_interval=300,
        )
        == 300
    )


def test_retry_after_overrides_backoff() -> None:
    assert (
        get_retry_delay(
            error=make_http_error(429, "3600"),
            failure_count=1,
            fetch_interval=300,
        )
        == 3600
    )


def test_backoff_overrides_short_retry_after() -> None:
    assert (
        get_retry_delay(
            error=make_http_error(503, "10"),
            failure_count=3,
            fetch_interval=300,
        )
        == 120
    )


def test_invalid_retry_after_uses_backoff() -> None:
    assert (
        get_retry_delay(
            error=make_http_error(429, "invalid"),
            failure_count=2,
            fetch_interval=300,
        )
        == 60
    )


def test_telegram_flood_wait_overrides_backoff() -> None:
    error = FloodWaitError(
        request=None,
        capture=3600,
    )

    assert (
        get_retry_delay(
            error=error,
            failure_count=1,
            fetch_interval=300,
        )
        == 3600
    )
