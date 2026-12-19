"""Run settings.

Precedence: CLI option > CQTF_* variable > .env > config/targets/<target>.yaml > default.
"""

from pathlib import Path
from typing import Any

from pydantic import Field, SecretStr
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)

from cqtf.targets.base import TargetKind


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CQTF_", env_file=".env", extra="ignore")

    target: TargetKind = TargetKind.FAKE
    image: str = "latest"
    base_url: str
    api_token: SecretStr | None = None
    ready_timeout_s: float = Field(default=300, gt=0)
    poll_interval_s: float = Field(default=1, gt=0)
    config_dir: Path = Path("config")

    @classmethod
    def load(cls, **cli: Any) -> "Settings":
        """Build settings from CLI values; None means the option was not given."""
        return cls(**{key: value for key, value in cli.items() if value is not None})

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # The target decides which YAML file applies, so resolve it first.
        known = {**dotenv_settings(), **env_settings(), **init_settings()}
        target = known.get("target", TargetKind.FAKE)
        config_dir = Path(known.get("config_dir", "config"))
        yaml_settings = YamlConfigSettingsSource(
            settings_cls, yaml_file=config_dir / "targets" / f"{target}.yaml"
        )
        return init_settings, env_settings, dotenv_settings, yaml_settings
