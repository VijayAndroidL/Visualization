"""Decide which tests apply to the selected target, image and features."""

from collections.abc import Collection

from cqtf.images.registry import ImageInfo, version_key
from cqtf.specs import Spec
from cqtf.targets.base import TargetKind


def exclusion_reason(
    spec: Spec, *, kind: TargetKind, image: ImageInfo, features: Collection[str]
) -> str | None:
    """Return why the test does not apply, or None if it should run."""
    if features and spec.feature not in features:
        return f"feature {spec.feature} not selected"
    if kind is not TargetKind.FAKE and kind.value not in spec.targets:
        return f"not specified for target {kind.value}"
    if spec.image_min and version_key(image.version) < version_key(spec.image_min):
        return f"needs image {spec.image_min} or newer"
    missing = [name for name in spec.requires if name not in image.capabilities]
    if missing:
        return f"image {image.version} lacks {', '.join(missing)}"
    return None
