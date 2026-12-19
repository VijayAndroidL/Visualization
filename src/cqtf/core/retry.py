"""Explicit waiting. This is the only module allowed to sleep."""

import time
from collections.abc import Callable


def pause(seconds: float) -> None:
    time.sleep(seconds)  # noqa: TID251


def wait_until(
    condition: Callable[[], bool],
    *,
    timeout: float,
    interval: float,
    description: str,
) -> None:
    """Poll until `condition` is true; raise TimeoutError after `timeout` seconds."""
    deadline = time.monotonic() + timeout
    while not condition():
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(f"Timed out after {timeout:g} s waiting for {description}")
        pause(min(interval, remaining))
