"""Choose the adapters for the selected target."""

from dataclasses import dataclass

import httpx

from cqtf.images.registry import ImageRegistry
from cqtf.targets.base import Target, TargetKind
from cqtf.targets.fake import FakeCQuenceServer, FakeImageRegistry, FakeTarget


class TargetNotAvailableError(Exception):
    pass


@dataclass(frozen=True)
class Backend:
    target: Target
    registry: ImageRegistry
    transport: httpx.BaseTransport | None = None  # None means the real network


def create_backend(kind: TargetKind) -> Backend:
    if kind is TargetKind.FAKE:
        return Backend(FakeTarget(), FakeImageRegistry(), httpx.MockTransport(FakeCQuenceServer()))
    raise TargetNotAvailableError(
        f"The {kind.value!r} target has no adapter yet: HARMAN's API, image store and "
        "authentication are not confirmed (see docs/PROJECT_CONTEXT.md). Use --target=fake."
    )
