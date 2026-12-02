# tests/test_helper_sisso_subpackages.py
import os
import sys
import importlib
import pytest

from sisso_active_learning_workflow.helper import helper_sisso_subpackages as helper

class FakeSpec:
    def __init__(self, locs):
        # mimics the spec you get from find_spec
        self.submodule_search_locations = locs

def test_find_submodules(tmp_path, monkeypatch):
    # Create a fake namespace package under tmp_path
    ns = tmp_path / "sisso_active_learning_workflow_modules"
    plugin_a = ns / "pluginA"
    plugin_b = ns / "pluginB"
    hidden   = ns / "_hidden"
    file_nb  = ns / "README.txt"

    for d in (plugin_a, plugin_b, hidden):
        d.mkdir(parents=True)
    file_nb.write_text("not a package")

    # Prepend tmp_path so normal imports could find things (though we override find_spec)
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()

    # Patch find_spec to point ONLY to our tmp_path namespace
    original_find_spec = importlib.util.find_spec
    def fake_find_spec(name, *args, **kwargs):
        if name == "sisso_active_learning_workflow_modules":
            return FakeSpec([str(ns)])
        return original_find_spec(name, *args, **kwargs)

    monkeypatch.setattr(importlib.util, "find_spec", fake_find_spec)

    found = helper.find_submodules("sisso_active_learning_workflow_modules")
    assert found == ["pluginA", "pluginB"]


def test_find_submodules_nonexistent_namespace():
    # No such namespace → empty list
    result = helper.find_submodules("no_such_namespace_pkg")
    assert result == []


def test_get_subpackage_information(tmp_path, monkeypatch):
    # Build namespace + subpackage + information.py
    base = tmp_path / "sisso_active_learning_workflow_modules" / "myplugin"
    base.mkdir(parents=True)
    info_py = base / "information.py"
    info_py.write_text("information = {'foo': 123, 'bar': 'baz'}")

    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()

    info = helper.get_subpackage_information("myplugin")
    assert info == {"foo": 123, "bar": "baz"}


def test_get_subpackage_information_missing():
    with pytest.raises(ModuleNotFoundError):
        helper.get_subpackage_information("does_not_exist")


def test_get_subpackage_information_legacy_module_name(tmp_path, monkeypatch):
    # plugins written for the earlier versions define the object in informations.py
    base = tmp_path / "sisso_active_learning_workflow_modules" / "legacyplugin"
    base.mkdir(parents=True)
    (base / "informations.py").write_text("information = 'legacy'")

    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()

    assert helper.get_subpackage_information("legacyplugin") == "legacy"


def test_get_subpackage_information_broken_plugin(tmp_path, monkeypatch):
    # an import error inside information.py must not be hidden by the fallback
    base = tmp_path / "sisso_active_learning_workflow_modules" / "brokenplugin"
    base.mkdir(parents=True)
    (base / "information.py").write_text("import a_module_that_does_not_exist")

    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()

    with pytest.raises(ModuleNotFoundError, match="a_module_that_does_not_exist"):
        helper.get_subpackage_information("brokenplugin")


def test_get_subpackage_information_no_information_module(tmp_path, monkeypatch):
    # the error names the module a plugin is expected to have
    base = tmp_path / "sisso_active_learning_workflow_modules" / "emptyplugin"
    base.mkdir(parents=True)

    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()

    with pytest.raises(ModuleNotFoundError, match=r"emptyplugin\.information'"):
        helper.get_subpackage_information("emptyplugin")
