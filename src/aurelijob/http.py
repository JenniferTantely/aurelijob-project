"""An HTTP client that stays polite with job sites (ADR 0002)."""

import time
from collections.abc import Callable, Mapping
from importlib.metadata import version
from typing import Any
from urllib.parse import urlsplit

import httpx

USER_AGENT = f"Aurelijob/{version('aurelijob')}"
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
MAX_RETRY_WAIT = 60.0


class PoliteClient:
    """GET with a plain User-Agent, a minimum interval per host, and retries on temporary errors
    that honor `Retry-After`."""

    def __init__(
        self,
        *,
        min_interval: float = 1.0,
        max_attempts: int = 3,
        timeout: float = 20.0,
        transport: httpx.BaseTransport | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._client = httpx.Client(
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
            follow_redirects=True,
            transport=transport,
        )
        self._min_interval = min_interval
        self._max_attempts = max_attempts
        self._clock = clock
        self._sleep = sleep
        self._last_request: dict[str, float] = {}

    def __enter__(self) -> PoliteClient:
        return self

    def __exit__(self, *_: object) -> None:
        self._client.close()

    def get_json(self, url: str, params: Mapping[str, str | int] | None = None) -> Any:
        return self._get(url, params).json()

    def get_text(self, url: str, params: Mapping[str, str | int] | None = None) -> str:
        """An HTML page, for sources without an API."""
        return self._get(url, params, accept="text/html").text

    def _get(
        self,
        url: str,
        params: Mapping[str, str | int] | None,
        accept: str = "application/json",
    ) -> httpx.Response:
        host = urlsplit(url).netloc
        for attempt in range(1, self._max_attempts + 1):
            self._wait_turn(host)
            try:
                response = self._client.get(url, params=params, headers={"Accept": accept})
            except httpx.TransportError:
                if attempt == self._max_attempts:
                    raise
                self._sleep(2.0**attempt)
                continue
            if response.status_code not in RETRY_STATUSES or attempt == self._max_attempts:
                response.raise_for_status()
                return response
            self._sleep(_retry_after(response) or 2.0**attempt)
        raise AssertionError("unreachable: the last attempt returns or raises")

    def _wait_turn(self, host: str) -> None:
        last = self._last_request.get(host)
        if last is not None:
            wait = self._min_interval - (self._clock() - last)
            if wait > 0:
                self._sleep(wait)
        self._last_request[host] = self._clock()


def _retry_after(response: httpx.Response) -> float | None:
    value = response.headers.get("Retry-After", "")
    try:
        return min(float(value), MAX_RETRY_WAIT)
    except ValueError:
        return None
