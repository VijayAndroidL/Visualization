"""CQuence image versions: listing and resolving."""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date


def version_key(version: str) -> tuple[int, ...]:
    """Order versions numerically, so that 2026.10 comes after 2026.9."""
    if not re.fullmatch(r"\d+(\.\d+)*", version):
        raise ValueError(f"Invalid image version: {version!r}")
    parts = [int(part) for part in version.split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()  # 2026.10.0 equals 2026.10
    return tuple(parts)


@dataclass(frozen=True)
class ImageInfo:
    version: str
    channel: str
    released: date
    capabilities: frozenset[str]


class ImageRegistry(ABC):
    @abstractmethod
    def available(self, channel: str | None = None) -> list[ImageInfo]:
        """List the images, optionally for one channel such as `nightly`."""

    def resolve(self, reference: str) -> ImageInfo:
        """Resolve an exact version, `latest`, or `latest:<channel>`."""
        name, _, channel = reference.partition(":")
        if name == "latest":
            images = self.available(channel or None)
            if images:
                return max(images, key=lambda image: version_key(image.version))
        for image in self.available():
            if image.version == reference:
                return image
        known = ", ".join(image.version for image in self.available()) or "none"
        raise LookupError(f"Unknown image {reference!r}. Available: {known}")
