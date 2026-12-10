import httpx
import pytest
import respx

from aurelijob.http import USER_AGENT, PoliteClient

URL = "https://jobs.example.com/api"


class FakeTime:
    def __init__(self) -> None:
        self.now = 100.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def client(time: FakeTime, min_interval: float = 1.0) -> PoliteClient:
    return PoliteClient(min_interval=min_interval, clock=time.clock, sleep=time.sleep)


@respx.mock
def test_sends_the_plain_user_agent() -> None:
    route = respx.get(URL).respond(json={"ok": True})
    with client(FakeTime()) as http:
        assert http.get_json(URL) == {"ok": True}
    assert route.calls.last.request.headers["User-Agent"] == USER_AGENT
    assert USER_AGENT.startswith("Aurelijob/")


@respx.mock
def test_waits_between_two_requests_to_the_same_host() -> None:
    respx.get(URL).respond(json={})
    time = FakeTime()
    with client(time, min_interval=1.0) as http:
        http.get_json(URL)
        http.get_json(URL)
    assert time.sleeps == [1.0]


@respx.mock
def test_retries_after_429_honoring_retry_after() -> None:
    respx.get(URL).mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "7"}),
            httpx.Response(200, json=[]),
        ]
    )
    time = FakeTime()
    with client(time, min_interval=0.0) as http:
        assert http.get_json(URL) == []
    assert 7.0 in time.sleeps


@respx.mock
def test_gives_up_after_the_last_attempt() -> None:
    respx.get(URL).respond(503)
    with client(FakeTime(), min_interval=0.0) as http, pytest.raises(httpx.HTTPStatusError):
        http.get_json(URL)


@respx.mock
def test_does_not_retry_a_client_error() -> None:
    route = respx.get(URL).respond(404)
    with client(FakeTime()) as http, pytest.raises(httpx.HTTPStatusError):
        http.get_json(URL)
    assert route.call_count == 1
