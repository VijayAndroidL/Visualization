"""Test specs: the YAML files that every test traces back to.

Run `python -m cqtf.specs` to validate all specs and refresh specs/schema.json.
"""

import json
import sys
from pathlib import Path
from typing import Annotated, Literal, Self

import yaml
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError, model_validator

from cqtf.images.registry import version_key


def _check_version(version: str) -> str:
    version_key(version)
    return version


Keyword = Literal["given", "when", "then", "and", "but"]
Text = Annotated[str, Field(min_length=1)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Automation(_Strict):
    status: Literal["planned", "automated"]
    owner: Text


class Spec(_Strict):
    id: Annotated[str, Field(pattern=r"^CQL-\d+-TC\d{2,}$")]
    story: Annotated[str, Field(pattern=r"^CQL-\d+$")]
    title: Text
    feature: Annotated[str, Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
    type: Annotated[
        list[Literal["api", "ui", "performance", "security", "feature"]], Field(min_length=1)
    ]
    priority: Literal["P1", "P2", "P3"]
    risk: Literal["low", "medium", "high"]
    targets: Annotated[list[Literal["virtual", "real"]], Field(min_length=1)]
    requires: list[Text] = []
    image_min: Annotated[str, AfterValidator(_check_version)] | None = None
    preconditions: list[Text] = []
    steps: Annotated[
        list[Annotated[dict[Keyword, Text], Field(min_length=1, max_length=1)]],
        Field(min_length=3),
    ]
    test_data: str | None = None
    expected_evidence: list[Text] = []
    automation: Automation

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if not self.id.startswith(f"{self.story}-"):
            raise ValueError(f"id {self.id} does not belong to story {self.story}")
        keywords = [next(iter(step)) for step in self.steps]
        if keywords[0] != "given" or "when" not in keywords or "then" not in keywords:
            raise ValueError("steps must start with 'given' and contain 'when' and 'then'")
        return self


class SpecError(Exception):
    pass


def load_specs(directory: Path) -> dict[str, Spec]:
    """Load specs/<feature>/<id>.yaml; report every problem at once."""
    specs: dict[str, Spec] = {}
    problems = []
    for path in sorted(directory.rglob("*.y*ml")):
        try:
            spec = Spec.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        except (yaml.YAMLError, ValidationError) as error:
            problems.append(f"{path}: {error}")
            continue
        # One fixed path per ID also rules out duplicate IDs.
        expected = directory / spec.feature / f"{spec.id}.yaml"
        if path != expected:
            problems.append(f"{path}: must be stored as {expected}")
        specs[spec.id] = spec
    if problems:
        raise SpecError("Invalid test specs:\n" + "\n".join(problems))
    return specs


def schema_text() -> str:
    return json.dumps(Spec.model_json_schema(), indent=2) + "\n"


def main(directory: Path = Path("specs")) -> int:
    try:
        specs = load_specs(directory)
    except SpecError as error:
        print(error, file=sys.stderr)
        return 1
    if not specs:
        print(f"No specs found in {directory.resolve()}", file=sys.stderr)
        return 1
    (directory / "schema.json").write_text(schema_text(), encoding="utf-8", newline="\n")
    print(f"{len(specs)} specs valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
