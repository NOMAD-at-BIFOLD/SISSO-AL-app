import os
import re
import warnings
from pathlib import Path

import pytest

from sisso_active_learning_workflow.helper.settings import (
    sisso_active_learning_workflow_settings,
    _ENV_PREFIX,
    _DEFAULT_CONFIG_FILE_PATH,
)

ENV_CFG = f"{_ENV_PREFIX.upper()}CONFIG_FILE"


# ----------------------------------------------------------------------
# Autouse fixture: ensure expanduser always points to a clean tmp_home
# ----------------------------------------------------------------------
@pytest.fixture(autouse=True)
def isolate_home(tmp_path, monkeypatch):
    # Redirect HOME to a fresh temp directory so default config never exists
    monkeypatch.setenv("HOME", str(tmp_path))
    # Also clear any override
    monkeypatch.delenv(ENV_CFG, raising=False)


def test_defaults_no_env():
    # No config file and no env override → no warnings
    with warnings.catch_warnings(record=True) as w:
        settings = sisso_active_learning_workflow_settings()

    assert not w, f"Unexpected warnings: {[str(x.message) for x in w]}"
    assert settings.CONFIG_FILE == _DEFAULT_CONFIG_FILE_PATH
    assert settings.MONGODB_URI == "mongodb://localhost:27017/"
    assert settings.MONGODB_DATABASE == "sisso-active-learning"
    assert settings.DEBUG is False
    assert settings.JOBFLOW_PROJECT is None


def test_missing_config_path_warns(tmp_path):
    fake_path = tmp_path / "does_not_exist.yaml"
    os.environ[ENV_CFG] = str(fake_path)

    warning_re = re.escape(f"{ENV_CFG} at {fake_path}") + r" does not exist"
    with pytest.warns(UserWarning, match=warning_re):
        settings = sisso_active_learning_workflow_settings()

    assert settings.CONFIG_FILE == str(fake_path)
    assert settings.JOBFLOW_PROJECT is None


def test_empty_config_file_warns(tmp_path):
    empty_file = tmp_path / "empty.yaml"
    empty_file.write_bytes(b"")
    os.environ[ENV_CFG] = str(empty_file)

    warning_re = re.escape(f"Using {ENV_CFG} at {empty_file}") + r" but it's empty"
    with pytest.warns(UserWarning, match=warning_re):
        settings = sisso_active_learning_workflow_settings()

    assert settings.CONFIG_FILE == str(empty_file)
    assert settings.JOBFLOW_PROJECT is None


def test_valid_config_file_overrides(tmp_path):
    cfg_file = tmp_path / "cfg.yaml"
    cfg_file.write_text(
        "JOBFLOW_PROJECT: overridden\nCONFIG_FILE: ignored_in_file\n"
    )
    os.environ[ENV_CFG] = str(cfg_file)

    # No warnings for a valid YAML
    with warnings.catch_warnings(record=True) as w:
        settings = sisso_active_learning_workflow_settings()
    assert not w

    assert settings.JOBFLOW_PROJECT == "overridden"
    # CONFIG_FILE remains the env-var path
    assert settings.CONFIG_FILE == str(cfg_file)


def test_env_variable_overrides_config_file(tmp_path, monkeypatch):
    cfg_file = tmp_path / "cfg.yaml"
    cfg_file.write_text("JOBFLOW_PROJECT: from_file\nMONGODB_DATABASE: db_from_file\n")
    monkeypatch.setenv(ENV_CFG, str(cfg_file))
    monkeypatch.setenv(f"{_ENV_PREFIX}JOBFLOW_PROJECT", "from_env")

    settings = sisso_active_learning_workflow_settings()

    assert settings.JOBFLOW_PROJECT == "from_env"
    assert settings.MONGODB_DATABASE == "db_from_file"
