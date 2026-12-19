"""In-memory stand-in for CQuence.

It lets the framework run without HARMAN access. A pass here says the framework works;
it says nothing about the product.
"""

import json
import struct
import zlib
from datetime import date

import httpx

from cqtf.images.registry import ImageInfo, ImageRegistry
from cqtf.targets.base import CapabilityManifest, Target, TargetKind

# Invented images; the older one lacks Bluetooth so that selection can be exercised.
FAKE_IMAGES = [
    ImageInfo(
        version="2026.10.0",
        channel="release",
        released=date(2026, 10, 1),
        capabilities=frozenset({"session.create"}),
    ),
    ImageInfo(
        version="2026.11.2",
        channel="nightly",
        released=date(2026, 11, 20),
        capabilities=frozenset({"session.create", "bluetooth"}),
    ),
]


def _png_1x1() -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        checksum = struct.pack(">I", zlib.crc32(kind + data))
        return struct.pack(">I", len(data)) + kind + data + checksum

    header = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)  # 1x1 pixel, 8-bit greyscale
    pixels = zlib.compress(b"\x00\x00")
    return (
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")
    )


class FakeImageRegistry(ImageRegistry):
    def available(self, channel: str | None = None) -> list[ImageInfo]:
        return [image for image in FAKE_IMAGES if channel in (None, image.channel)]


class FakeTarget(Target):
    kind = TargetKind.FAKE

    def __init__(self) -> None:
        self._image: ImageInfo | None = None
        self._log: list[str] = []

    def provision(self, image: ImageInfo) -> None:
        self._image = image
        self._log.append(f"provisioned {image.version}")

    def wait_ready(self, timeout: float) -> None:
        self._running_image()

    def manifest(self) -> CapabilityManifest:
        image = self._running_image()
        return CapabilityManifest(image.version, image.capabilities)

    def shell(self, command: str) -> str:
        self._running_image()
        self._log.append(f"shell: {command}")
        return ""

    def logs(self) -> str:
        return "\n".join(self._log)

    def screenshot(self) -> bytes:
        self._running_image()
        return _png_1x1()

    def release(self) -> None:
        self._image = None
        self._log.append("released")

    def _running_image(self) -> ImageInfo:
        if self._image is None:
            raise RuntimeError("Target is not provisioned")
        return self._image


class FakeCQuenceServer:
    """Implements the placeholder sessions API as an httpx transport handler."""

    def __init__(self, polls_until_running: int = 2) -> None:
        self._polls_until_running = polls_until_running
        self._sessions: dict[str, dict[str, str]] = {}
        self._polls: dict[str, int] = {}
        self._created = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        match request.method, request.url.path.strip("/").split("/"):
            case "POST", ["sessions"]:
                return self._create(json.loads(request.content)["image"])
            case "GET", ["sessions"]:
                return httpx.Response(200, json={"items": list(self._sessions.values())})
            case "GET", ["sessions", session_id] if session_id in self._sessions:
                return httpx.Response(200, json=self._poll(session_id))
            case "DELETE", ["sessions", session_id] if session_id in self._sessions:
                del self._sessions[session_id]
                return httpx.Response(204)
        return httpx.Response(404, json={"error": "not found"})

    def _create(self, image: str) -> httpx.Response:
        if image not in {known.version for known in FAKE_IMAGES}:
            return httpx.Response(422, json={"error": f"unknown image {image}"})
        self._created += 1
        session_id = f"s{self._created}"
        self._sessions[session_id] = {"id": session_id, "image": image, "status": "starting"}
        self._polls[session_id] = 0
        return httpx.Response(201, json=self._sessions[session_id])

    def _poll(self, session_id: str) -> dict[str, str]:
        self._polls[session_id] += 1
        if self._polls[session_id] >= self._polls_until_running:
            self._sessions[session_id]["status"] = "running"
        return self._sessions[session_id]
