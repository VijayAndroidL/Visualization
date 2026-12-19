"""Shared fixtures for product tests. Each test cleans up what it creates."""

from collections.abc import Callable, Iterator

import pytest

from cqtf.clients.api.sessions import CQuenceApi, Session


@pytest.fixture
def start_session(api: CQuenceApi) -> Iterator[Callable[[str], Session]]:
    """Start sessions that are stopped after the test."""
    started: list[Session] = []

    def start(image_version: str) -> Session:
        session = api.sessions.start(image_version)
        started.append(session)
        return session

    yield start
    for session in started:
        api.sessions.stop(session.id)
