"""pytest plugin: options, fixtures, spec tracing, test selection and failure evidence."""

import json
from collections.abc import Generator, Iterator
from pathlib import Path

import pytest
from pydantic import ValidationError

from cqtf.clients.api.base import ApiClient
from cqtf.clients.api.sessions import CQuenceApi
from cqtf.core.config import Settings
from cqtf.core.evidence import Evidence
from cqtf.core.selection import exclusion_reason
from cqtf.images.registry import ImageInfo
from cqtf.specs import SpecError, load_specs
from cqtf.targets.base import Target, TargetKind
from cqtf.targets.factory import Backend, TargetNotAvailableError, create_backend

LAYERS = ("api", "ui", "performance", "security", "feature")

_run_key = pytest.StashKey[tuple[Settings, Backend, ImageInfo]]()


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("cqtf", "CQuence test framework")
    group.addoption("--target", choices=[kind.value for kind in TargetKind])
    group.addoption("--image", help="image version, 'latest' or 'latest:<channel>'")
    group.addoption(
        "--feature", action="append", default=[], help="run only this feature; repeatable"
    )


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "spec(id): the spec that this test automates")
    config.addinivalue_line("markers", "smoke: fast checks for every pull request")
    for layer in LAYERS:
        config.addinivalue_line("markers", f"{layer}: set automatically for tests/{layer}/")
    if not hasattr(config, "workerinput"):
        _selection_file(config).unlink(missing_ok=True)


def pytest_itemcollected(item: pytest.Item) -> None:
    parts = _suite_path(item)
    if parts and parts[0] in LAYERS:
        item.add_marker(parts[0])


# trylast: -m and -k filter first, so the report lists only tests the user asked for.
@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    suite = [item for item in items if _suite_path(item)]
    if not suite:
        return
    settings, _, image = _run(config)
    try:
        specs = load_specs(config.rootpath / "specs")
    except SpecError as error:
        raise pytest.UsageError(str(error)) from error

    features = set(config.getoption("--feature"))
    unknown = features - {spec.feature for spec in specs.values()}
    if unknown:
        raise pytest.UsageError(f"Unknown feature: {', '.join(sorted(unknown))}")

    excluded: dict[pytest.Item, str] = {}
    for item in suite:
        marker = item.get_closest_marker("spec")
        spec_id = marker.args[0] if marker and marker.args else None
        if spec_id not in specs:
            raise pytest.UsageError(
                f"{item.nodeid}: needs @pytest.mark.spec with an ID from specs/ (got {spec_id})"
            )
        item.user_properties.append(("spec", spec_id))
        reason = exclusion_reason(
            specs[spec_id], kind=settings.target, image=image, features=features
        )
        if reason:
            excluded[item] = reason

    if excluded:
        config.hook.pytest_deselected(items=list(excluded))
        items[:] = [item for item in items if item not in excluded]
    _write_selection(config, settings, image, excluded)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item,
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    report = yield
    target = getattr(item, "funcargs", {}).get("target")
    if report.when == "call" and report.failed and isinstance(target, Target):
        evidence = Evidence(item.config.rootpath / "reports" / "evidence", item.nodeid)
        problems = evidence.capture_target(target)
        report.sections.append(("Evidence", "\n".join([str(evidence.directory), *problems])))
    return report


def pytest_terminal_summary(
    terminalreporter: pytest.TerminalReporter, config: pytest.Config
) -> None:
    path = _selection_file(config)
    if not path.exists():
        return
    selection = json.loads(path.read_text(encoding="utf-8"))
    terminalreporter.section("CQuence run")
    terminalreporter.line(f"target: {selection['target']}, image: {selection['image']}")
    if selection["simulated"]:
        terminalreporter.line("SIMULATED: checks the framework only, not the CQuence product.")
    for test, reason in selection["excluded"].items():
        terminalreporter.line(f"not applicable: {test} ({reason})")


@pytest.fixture(scope="session")
def settings(pytestconfig: pytest.Config) -> Settings:
    return _run(pytestconfig)[0]


@pytest.fixture(scope="session")
def image(pytestconfig: pytest.Config) -> ImageInfo:
    """The resolved CQuence image under test."""
    return _run(pytestconfig)[2]


@pytest.fixture(scope="session")
def target(pytestconfig: pytest.Config) -> Iterator[Target]:
    """The device under test, running the selected image. Released even if setup fails."""
    settings, backend, image = _run(pytestconfig)
    device = backend.target
    try:
        device.provision(image)
        device.wait_ready(settings.ready_timeout_s)
        running = device.manifest().image_version
        if running != image.version:
            raise RuntimeError(f"Target runs image {running}, expected {image.version}")
        yield device
    finally:
        device.release()


@pytest.fixture(scope="session")
def api(pytestconfig: pytest.Config, target: Target) -> Iterator[CQuenceApi]:
    settings, backend, _ = _run(pytestconfig)
    client = ApiClient(settings.base_url, token=settings.api_token, transport=backend.transport)
    yield CQuenceApi(client, poll_interval_s=settings.poll_interval_s)
    client.close()


def _run(config: pytest.Config) -> tuple[Settings, Backend, ImageInfo]:
    """Resolve settings, adapters and image once per pytest process."""
    if _run_key not in config.stash:
        try:
            settings = Settings.load(
                target=config.getoption("--target"),
                image=config.getoption("--image"),
                config_dir=config.rootpath / "config",
            )
            backend = create_backend(settings.target)
            image = backend.registry.resolve(settings.image)
        except (ValidationError, TargetNotAvailableError, LookupError) as error:
            raise pytest.UsageError(str(error)) from error
        config.stash[_run_key] = (settings, backend, image)
    return config.stash[_run_key]


def _suite_path(item: pytest.Item) -> tuple[str, ...]:
    """Path parts below tests/, or () for anything else, such as unit tests."""
    root: Path = item.config.rootpath / "tests"
    return item.path.relative_to(root).parts if item.path.is_relative_to(root) else ()


def _selection_file(config: pytest.Config) -> Path:
    return config.rootpath / "reports" / "selection.json"


def _write_selection(
    config: pytest.Config, settings: Settings, image: ImageInfo, excluded: dict[pytest.Item, str]
) -> None:
    worker = getattr(config, "workerinput", {"workerid": "gw0"})
    if worker["workerid"] != "gw0":
        return  # every xdist worker collects the same tests; one file is enough
    path = _selection_file(config)
    path.parent.mkdir(exist_ok=True)
    selection = {
        "target": settings.target.value,
        "image": image.version,
        "simulated": settings.target is TargetKind.FAKE,
        "excluded": {item.nodeid: reason for item, reason in excluded.items()},
    }
    path.write_text(json.dumps(selection, indent=2), encoding="utf-8")
