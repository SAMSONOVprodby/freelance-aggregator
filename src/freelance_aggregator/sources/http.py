import httpx


def create_http_client(
    timeout: float = 10.0,
) -> httpx.Client:
    return httpx.Client(
        timeout=httpx.Timeout(timeout),
        follow_redirects=False,
        headers={
            "User-Agent": "FreelanceAggregator/0.1.0",
        },
    )
