from pathlib import Path

import pytest
from pydantic import ValidationError

from cqtf.core.config import Settings
from cqtf.targets.base import TargetKind


@pytest.fixture
def config_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name in ("TARGET", "IMAGE", "BASE_URL", "API_TOKEN", "READY_TIMEOUT_S"):
        monkeypatch.delenv(f"CQTF_{name}", raising=False)
    monkeypatch.chdir(tmp_path)  # keeps a developer's own .env out of the tests
    targets = tmp_path / "config" / "targets"
    targets.mkdir(parents=True)
    (targets / "fake.yaml").write_text("base_url: http://fake\nready_timeout_s: 5\n")
    (targets / "virtual.yaml").write_text("base_url: http://virtual\n")
    return tmp_path / "config"


def test_precedence_is_cli_then_env_then_dotenv_then_yaml_then_default(
    config_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def timeout(**cli: object) -> float:
        return Settings.load(config_dir=config_dir, **cli).ready_timeout_s

    assert Settings.load(config_dir=config_dir, target="virtual").ready_timeout_s == 300
    assert timeout() == 5
    Path(".env").write_text("CQTF_READY_TIMEOUT_S=6\n")
    assert timeout() == 6
    monkeypatch.setenv("CQTF_READY_TIMEOUT_S", "7")
    assert timeout() == 7
    assert timeout(ready_timeout_s=8) == 8


def test_target_from_environment_selects_the_matching_yaml(
    config_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CQTF_TARGET", "virtual")
    settings = Settings.load(config_dir=config_dir, target=None)
    assert (settings.target, settings.base_url) == (TargetKind.VIRTUAL, "http://virtual")


def test_token_is_hidden_when_settings_are_printed(
    config_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CQTF_API_TOKEN", "top-secret")
    settings = Settings.load(config_dir=config_dir)
    assert settings.api_token is not None
    assert "top-secret" not in repr(settings)


def test_missing_target_file_is_an_error(config_dir: Path) -> None:
    with pytest.raises(ValidationError, match="base_url"):
        Settings.load(config_dir=config_dir, target="real")
