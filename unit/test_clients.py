import logging
from collections.abc import Callable

import httpx
import pytest
from pydantic import SecretStr, ValidationError

from cqtf.clients.api.base import ApiClient, ApiError
from cqtf.clients.api.sessions import Session, SessionsClient
from cqtf.core.retry import wait_until
from cqtf.targets.fake import FakeCQuenceServer

SESSION = {"id": "s1", "image": "2026.10.0", "status": "running"}


def client(handler: Callable[[httpx.Request], httpx.Response]) -> ApiClient:
    return ApiClient(
        "http://test.invalid",
        token=SecretStr("top-secret"),
        transport=httpx.MockTransport(handler),
        backoff_s=0,
    )


def test_get_retries_gateway_errors_and_connection_errors() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ConnectError("down")
        return httpx.Response(503) if calls == 2 else httpx.Response(200, json=SESSION)

    assert client(handler).get("/sessions/s1", Session).id == "s1"
    assert calls == 3


@pytest.mark.parametrize(
    ("method", "status", "expected_calls"), [("GET", 503, 3), ("GET", 500, 1), ("POST", 503, 1)]
)
def test_failures_are_raised_after_the_allowed_attempts(
    method: str, status: int, expected_calls: int
) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status)

    api = client(handler)
    with pytest.raises(ApiError) as error:
        api.get("/x", Session) if method == "GET" else api.post("/x", {}, Session)

    assert error.value.status_code == status
    assert calls == expected_calls


def test_connection_error_is_raised_when_retries_run_out() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    with pytest.raises(httpx.ConnectError):
        client(handler).get("/x", Session)


def test_token_is_sent_but_never_logged(caplog: pytest.LogCaptureFixture) -> None:
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers["Authorization"])
        return httpx.Response(200, json=SESSION)

    with caplog.at_level(logging.DEBUG):
        client(handler).get("/sessions/s1", Session)

    assert seen == ["Bearer top-secret"]
    assert "top-secret" not in caplog.text


def test_response_that_breaks_the_schema_is_rejected() -> None:
    with pytest.raises(ValidationError):
        client(lambda request: httpx.Response(200, json={"id": "s1"})).get("/x", Session)


def test_session_that_never_runs_times_out() -> None:
    sessions = SessionsClient(
        client(FakeCQuenceServer(polls_until_running=10**9)), poll_interval_s=0.001
    )
    session = sessions.start("2026.10.0")

    with pytest.raises(TimeoutError, match="session s1 to run"):
        sessions.wait_until_running(session.id, timeout=0.05)


def test_failed_session_is_reported_without_waiting() -> None:
    sessions = SessionsClient(
        client(lambda request: httpx.Response(200, json={**SESSION, "status": "failed"})),
        poll_interval_s=60,
    )
    with pytest.raises(RuntimeError, match="failed to start"):
        sessions.wait_until_running("s1", timeout=60)


def test_wait_until_checks_once_even_with_no_time_left() -> None:
    wait_until(lambda: True, timeout=0, interval=1, description="nothing")
