"""Sessions service client.

PLACEHOLDER CONTRACT: the paths, fields and status names below are assumptions based on
docs/BLUEPRINT.md. Confirm them against HARMAN's API documentation before use on a
virtual or real target.
"""

from enum import StrEnum

from pydantic import BaseModel

from cqtf.clients.api.base import ApiClient
from cqtf.core.retry import wait_until


class SessionStatus(StrEnum):
    STARTING = "starting"
    RUNNING = "running"
    FAILED = "failed"


class Session(BaseModel):
    id: str
    image: str
    status: SessionStatus


class SessionList(BaseModel):
    items: list[Session]


class SessionsClient:
    def __init__(self, api: ApiClient, *, poll_interval_s: float) -> None:
        self._api = api
        self._poll_interval_s = poll_interval_s

    def start(self, image: str) -> Session:
        return self._api.post("/sessions", {"image": image}, Session)

    def get(self, session_id: str) -> Session:
        return self._api.get(f"/sessions/{session_id}", Session)

    def list_all(self) -> list[Session]:
        return self._api.get("/sessions", SessionList).items

    def stop(self, session_id: str) -> None:
        self._api.delete(f"/sessions/{session_id}")

    def wait_until_running(self, session_id: str, *, timeout: float) -> Session:
        current = self.get(session_id)

        def is_running() -> bool:
            nonlocal current
            current = self.get(session_id)
            if current.status is SessionStatus.FAILED:
                raise RuntimeError(f"Session {session_id} failed to start")
            return current.status is SessionStatus.RUNNING

        wait_until(
            is_running,
            timeout=timeout,
            interval=self._poll_interval_s,
            description=f"session {session_id} to run",
        )
        return current


class CQuenceApi:
    """Entry point for tests: one attribute per service."""

    def __init__(self, client: ApiClient, *, poll_interval_s: float) -> None:
        self.sessions = SessionsClient(client, poll_interval_s=poll_interval_s)
