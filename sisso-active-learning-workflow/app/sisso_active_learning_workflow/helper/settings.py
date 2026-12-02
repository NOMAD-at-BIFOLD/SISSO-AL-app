"""Settings for sisso-active-learning-workflow."""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any, Optional

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_CONFIG_FILE_PATH = "~/.sisso-active-learning-workflow.yaml"
_ENV_PREFIX = "SISSO_AL_"


class sisso_active_learning_workflow_settings(BaseSettings):
    """
    Settings for sisso-active-learning-workflow.

    The way to modify these is to modify ~/.sisso-active-learning-workflow.yaml,
    or to set the environment variables with the SISSO_AL_ prefix,
    e.g. SISSO_AL_JOBFLOW_PROJECT.
    """

    CONFIG_FILE: str = Field(
        _DEFAULT_CONFIG_FILE_PATH, description="File to load alternative defaults from."
    )

    MONGODB_URI: str = Field(
        "mongodb://localhost:27017/",
        description="URI of the MongoDB server storing the projects of the app.",
    )

    MONGODB_DATABASE: str = Field(
        "sisso-active-learning",
        description="Name of the MongoDB database storing the projects of the app.",
    )

    JOBFLOW_PROJECT: Optional[str] = Field(
        None,
        description="Name of the jobflow-remote project used to run the calculations. "
        "If not set, the default jobflow-remote project is used.",
    )

    DEBUG: bool = Field(
        False,
        description="Run the development server in the debug mode. It enables the "
        "interactive debugger, which allows to execute arbitrary code, so it must "
        "never be used if the app is accessible by anybody else.",
    )

    model_config = SettingsConfigDict(env_prefix=_ENV_PREFIX)

    @model_validator(mode="before")
    @classmethod
    def load_default_settings(cls, values: dict[str, Any]) -> dict[str, Any]:
        """Load settings from file or environment variables.

        Loads settings from a root file if available and uses that as defaults in
        place of built-in defaults.

        This allows setting of the config file path through environment variables.
        """
        from monty.serialization import loadfn

        config_file_path = values.get(key := "CONFIG_FILE", _DEFAULT_CONFIG_FILE_PATH)
        env_var_name = f"{_ENV_PREFIX.upper()}{key}"
        config_file_path = Path(config_file_path).expanduser()

        new_values = {}
        if config_file_path.exists():
            if config_file_path.stat().st_size == 0:
                warnings.warn(
                    f"Using {env_var_name} at {config_file_path} but it's empty",
                    stacklevel=2,
                )
            else:
                try:
                    new_values.update(loadfn(config_file_path))
                except ValueError:
                    raise SyntaxError(
                        f"{env_var_name} at {config_file_path} is unparsable"
                    ) from None
        # warn if config path is not the default but file doesn't exist
        elif config_file_path != Path(_DEFAULT_CONFIG_FILE_PATH).expanduser():
            warnings.warn(
                f"{env_var_name} at {config_file_path} does not exist", stacklevel=2
            )

        return new_values | values
