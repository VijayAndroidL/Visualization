"""Run the plugin the way users do: pytest in a separate process on a small project."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    for name in ("config", "specs"):
        shutil.copytree(ROOT / name, tmp_path / name)
    (tmp_path / "pytest.ini").write_text("[pytest]\naddopts = --strict-markers\n")
    (tmp_path / "tests" / "api").mkdir(parents=True)
    return tmp_path


def run(project: Path, body: str, *args: str) -> tuple[int, str]:
    (project / "tests" / "api" / "test_it.py").write_text(f"import pytest\n{body}")
    env = {key: value for key, value in os.environ.items() if not key.startswith("CQTF_")}
    result = subprocess.run(
        [sys.executable, "-m", "pytest", *args],
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return result.returncode, result.stdout + result.stderr


TRACED = '@pytest.mark.spec("CQL-123-TC01")\n'
PASSING = TRACED + "def test_it(target): assert target.manifest().supports('session.create')\n"


def test_passing_run_is_labelled_as_simulated(project: Path) -> None:
    code, output = run(project, PASSING, "-m", "api", "--junitxml=junit.xml")
    assert code == 0, output
    assert "SIMULATED" in output
    assert "target: fake, image: 2026.11.2" in output
    assert 'value="CQL-123-TC01"' in (project / "junit.xml").read_text()


def test_summary_is_shown_for_parallel_runs(project: Path) -> None:
    code, output = run(project, PASSING, "-n", "2")
    assert code == 0, output
    assert "SIMULATED" in output


def test_failure_stores_target_evidence_and_releases_the_target(project: Path) -> None:
    code, output = run(project, TRACED + "def test_it(target): assert False\n")
    assert code == 1, output
    (directory,) = (project / "reports" / "evidence").iterdir()
    assert "provisioned 2026.11.2" in (directory / "target.log").read_text()
    assert (directory / "screenshot.png").read_bytes().startswith(b"\x89PNG")


def test_test_that_does_not_apply_is_deselected_with_a_reason(project: Path) -> None:
    spec = project / "specs" / "session-management" / "CQL-123-TC01.yaml"
    spec.write_text(spec.read_text().replace('"2026.10"', '"2027.1"'))
    code, output = run(project, PASSING)
    assert code == pytest.ExitCode.NO_TESTS_COLLECTED, output
    assert "not applicable" in output
    assert "needs image 2027.1 or newer" in output


@pytest.mark.parametrize(
    ("body", "args", "message"),
    [
        ("def test_it(): pass\n", [], "needs @pytest.mark.spec"),
        ('@pytest.mark.spec("CQL-9-TC01")\ndef test_it(): pass\n', [], "got CQL-9-TC01"),
        (PASSING, ["--image=1.0"], "Unknown image '1.0'"),
        (PASSING, ["--feature=nope"], "Unknown feature: nope"),
    ],
)
def test_mistakes_stop_the_run(project: Path, body: str, args: list[str], message: str) -> None:
    code, output = run(project, body, *args)
    assert code == pytest.ExitCode.USAGE_ERROR, output
    assert message in output


@pytest.mark.parametrize("target", ["virtual", "real"])
def test_unconfirmed_targets_refuse_to_run(project: Path, target: str) -> None:
    code, output = run(project, PASSING, f"--target={target}")
    assert code == pytest.ExitCode.USAGE_ERROR, output
    assert "has no adapter yet" in output
