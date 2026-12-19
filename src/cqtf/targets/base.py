"""The Target interface: one device under test, whatever it runs on."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum

from cqtf.images.registry import ImageInfo


class TargetKind(StrEnum):
    FAKE = "fake"  # in-memory simulation; tests the framework, not the product
    VIRTUAL = "virtual"
    REAL = "real"


@dataclass(frozen=True)
class CapabilityManifest:
    """What the image on this target reports that it supports."""

    image_version: str
    capabilities: frozenset[str]

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities


class Target(ABC):
    kind: TargetKind

    @abstractmethod
    def provision(self, image: ImageInfo) -> None:
        """Put `image` on the target and start it."""

    @abstractmethod
    def wait_ready(self, timeout: float) -> None:
        """Block until the target is usable, or raise TimeoutError."""

    @abstractmethod
    def manifest(self) -> CapabilityManifest: ...

    @abstractmethod
    def shell(self, command: str) -> str: ...

    @abstractmethod
    def logs(self) -> str: ...

    @abstractmethod
    def screenshot(self) -> bytes:
        """Return a PNG image."""

    @abstractmethod
    def release(self) -> None:
        """Free the target. Must be safe to call twice and after a failed provision."""
