from pathlib import Path
from typing import Any

import pytest
import yaml

from cqtf.core.selection import exclusion_reason
from cqtf.images.registry import version_key
from cqtf.specs import Spec, SpecError, load_specs, main, schema_text
from cqtf.targets.base import TargetKind
from cqtf.targets.fake import FakeImageRegistry

ROOT = Path(__file__).parents[1]


def spec_data(**changes: Any) -> dict[str, Any]:
    return {
        "id": "CQL-1-TC01",
        "story": "CQL-1",
        "title": "Pair a phone",
        "feature": "bluetooth",
        "type": ["feature"],
        "priority": "P1",
        "risk": "low",
        "targets": ["virtual"],
        "steps": [{"given": "a"}, {"when": "b"}, {"then": "c"}],
        "automation": {"status": "planned", "owner": "qa"},
        **changes,
    }


def write(directory: Path, data: dict[str, Any], name: str = "bluetooth/CQL-1-TC01.yaml") -> None:
    path = directory / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")


def test_repository_specs_are_valid_and_schema_is_current() -> None:
    assert load_specs(ROOT / "specs")
    committed = (ROOT / "specs" / "schema.json").read_text(encoding="utf-8")
    assert committed == schema_text(), "Run: python -m cqtf.specs"


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"story": "CQL-2"}, "does not belong to story"),
        ({"steps": [{"given": "a"}, {"when": "b"}, {"and": "c"}]}, "must start with 'given'"),
        ({"image_min": "newest"}, "Invalid image version"),
        ({"prioriti": "P1"}, "Extra inputs"),
        ({"targets": []}, "at least 1 item"),
    ],
)
def test_malformed_specs_are_rejected(
    tmp_path: Path, changes: dict[str, Any], message: str
) -> None:
    write(tmp_path, spec_data(**changes))
    with pytest.raises(SpecError, match=message):
        load_specs(tmp_path)
    assert main(tmp_path) == 1


def test_spec_in_the_wrong_place_is_rejected(tmp_path: Path) -> None:
    write(tmp_path, spec_data(), "wifi/CQL-1-TC01.yaml")
    with pytest.raises(SpecError, match="must be stored as"):
        load_specs(tmp_path)


def test_main_writes_the_schema_and_fails_without_specs(tmp_path: Path) -> None:
    assert main(tmp_path) == 1
    write(tmp_path, spec_data())
    assert main(tmp_path) == 0
    assert (tmp_path / "schema.json").read_text(encoding="utf-8") == schema_text()


@pytest.mark.parametrize(
    ("changes", "kind", "image", "features", "expected"),
    [
        ({}, "virtual", "2026.11.2", [], None),
        ({}, "virtual", "2026.11.2", ["bluetooth"], None),
        ({}, "virtual", "2026.11.2", ["wifi"], "feature bluetooth not selected"),
        ({}, "real", "2026.11.2", [], "not specified for target real"),
        ({}, "fake", "2026.11.2", [], None),
        ({"requires": ["bluetooth"]}, "virtual", "2026.11.2", [], None),
        ({"requires": ["bluetooth"]}, "virtual", "2026.10.0", [], "2026.10.0 lacks bluetooth"),
        ({"image_min": "2026.11"}, "virtual", "2026.10.0", [], "needs image 2026.11 or newer"),
        ({"image_min": "2026.10"}, "virtual", "2026.10.0", [], None),
    ],
)
def test_selection(
    changes: dict[str, Any], kind: str, image: str, features: list[str], expected: str | None
) -> None:
    reason = exclusion_reason(
        Spec.model_validate(spec_data(**changes)),
        kind=TargetKind(kind),
        image=FakeImageRegistry().resolve(image),
        features=features,
    )
    assert reason == expected if expected is None else expected in (reason or "")


def test_image_references() -> None:
    registry = FakeImageRegistry()
    assert registry.resolve("latest").version == "2026.11.2"
    assert registry.resolve("latest:release").version == "2026.10.0"
    for unknown in ("1.0", "latest:lts"):
        with pytest.raises(LookupError, match=r"Available: 2026\.10\.0"):
            registry.resolve(unknown)


def test_versions_are_compared_as_numbers() -> None:
    assert version_key("2026.10") > version_key("2026.9")
    assert version_key("2026.10.0") == version_key("2026.10")
