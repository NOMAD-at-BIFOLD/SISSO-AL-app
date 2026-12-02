# tests/test_plugin_contract.py
"""
The contract between the app and the plugins, checked for every installed plugin.

With the app alone, the only plugin is the one of the end-to-end tests. To check
your own plugin, install it into the same environment and run this file.
"""
import base64
import dataclasses
import inspect
import numbers
import tarfile
from pathlib import Path

import pandas as pd
import pytest

import sisso_active_learning_workflow.helper.helper_mongodb as helper_mongodb
import sisso_active_learning_workflow.helper.helper_sessions as helper_sessions
from sisso_active_learning_workflow.helper.atomic_features import (
    atomic_features_descriptions,
    get_atomic_feature,
)
from sisso_active_learning_workflow.helper.helper_sisso_subpackages import (
    get_subpackage_information,
    list_subpackages,
)
from sisso_active_learning_workflow.helper.sisso_subpackages import SISSOSubPackage

STRING_FIELDS = [
    "name",
    "demo_name",
    "target_name",
    "description",
    "input_demo_session_label",
    "description_md_1",
    "description_md_upload",
    "description_md_featurizing",
    "description_md_model_training",
    "description_md_active_learning",
]
# a demo project is named <demo_name>-<uuid4>
DEMO_SUFFIX = "-00000000-0000-4000-8000-000000000000"


def test_plugins_are_installed():
    assert list_subpackages, "no plugins found"


@pytest.fixture(params=list_subpackages)
def information(request):
    return get_subpackage_information(request.param)


# ----------------------------------------------------------------
# The `information` object and its fields
# ----------------------------------------------------------------
def test_information_is_a_subpackage(information):
    assert isinstance(information, SISSOSubPackage)
    for field in dataclasses.fields(SISSOSubPackage):
        assert hasattr(information, field.name), f"the field {field.name} is missing"


def test_text_fields(information):
    for name in STRING_FIELDS:
        assert isinstance(getattr(information, name), str), f"{name} is not a string"
    for name in ["name", "demo_name", "target_name", "input_demo_session_label"]:
        assert getattr(information, name).strip(), f"{name} is empty"
    assert set(information.plot_texts) >= {"text1", "text2", "text3"}
    assert all(isinstance(text, str) for text in information.plot_texts.values())


def test_target_name_has_a_unit(information):
    # the unit is read from the parentheses, e.g. "bulk_modulus (eV/AA^3)"
    target_name = information.target_name
    assert "(" in target_name and target_name.rstrip().endswith(")"), target_name
    assert target_name.split("(")[1].split(")")[0].strip(), "the unit is empty"


def test_demo_name_gives_valid_project_names(information):
    assert helper_sessions.is_valid_session_id(information.demo_name + DEMO_SUFFIX)


def test_active_learning_settings(information):
    assert isinstance(information.use_template_geometry, bool)
    assert isinstance(information.acquisition_max, bool)
    x1, x2 = information.MLI_range
    assert isinstance(x1, numbers.Real) and isinstance(x2, numbers.Real)
    assert x1 < x2
    if information.max_uncertainty is not None:
        assert isinstance(information.max_uncertainty, numbers.Real)
        assert information.max_uncertainty > 0


def test_default_features(information):
    assert isinstance(information.default_preload_user_provided_features_list, list)
    for feature in information.default_atomic_features_list:
        assert feature in atomic_features_descriptions, f"unknown atomic feature {feature}"


def test_names_are_unique_among_the_plugins():
    plugins = [get_subpackage_information(name) for name in list_subpackages]
    for field in ["name", "demo_name", "target_name"]:
        values = [getattr(plugin, field) for plugin in plugins]
        assert len(values) == len(set(values)), f"{field} is not unique: {values}"


# ----------------------------------------------------------------
# The example files offered for download
# ----------------------------------------------------------------
def test_example_archive(information):
    path = Path(information.example_path)
    assert path.is_file(), f"{path} does not exist"
    with tarfile.open(path) as archive:
        files = [member.name for member in archive.getmembers() if member.isfile()]
    assert files, "the example archive is empty"


# ----------------------------------------------------------------
# The methods
# ----------------------------------------------------------------
def test_active_learning_goal(information):
    goals = []
    for value in [0.0, 1.0e6, -1.0e6]:
        goal = information.update_active_learning_goal(goals, pd.Series([value]), value)
        assert isinstance(goal, numbers.Real), "the goal has to be a number"
        goals.append(goal)


@pytest.mark.parametrize(
    "method, first_argument",
    [("query_new_material_submit_flow", "atoms"), ("query_new_material_output", "flow")],
)
def test_workflow_methods_accept_the_arguments_of_the_app(information, method, first_argument):
    signature = inspect.signature(getattr(information, method))
    # the app calls the methods with these keyword arguments
    signature.bind(**{first_argument: None, "formula": None, "directory": None, "session_id": "s"})


# ----------------------------------------------------------------
# Loading the demo example into a project
# ----------------------------------------------------------------
@pytest.fixture
def demo_project(information, tmp_path, monkeypatch):
    """An empty demo project in an in-memory database, as created by the Start page."""
    mongomock = pytest.importorskip("mongomock")
    import mongomock.gridfs

    mongomock.gridfs.enable_gridfs_integration()
    monkeypatch.setattr(helper_mongodb, "db", mongomock.MongoClient()["plugin-contract"])
    monkeypatch.setattr(helper_sessions.tempfile, "gettempdir", lambda: str(tmp_path))
    session_id = information.demo_name + DEMO_SUFFIX
    helper_sessions.get_upload_directory(session_id).mkdir(parents=True)
    return session_id


def test_auto_load_demo_example(information, demo_project):
    session_id = demo_project
    target = information.target_name

    df1, df2, content3, data3, name3 = information.auto_load_demo_example(session_id)

    # the spreadsheets are saved in the project and can be loaded back
    for returned, name in [(df1, "calculated_materials_0.csv"), (df2, "candidate_materials_0.csv")]:
        assert isinstance(returned, pd.DataFrame) and len(returned) > 0
        loaded = helper_mongodb.load_df_from_db(name, session_id)
        assert loaded is not None, f"{name} is not saved in the project"
        pd.testing.assert_frame_equal(loaded, returned.reset_index(drop=True), check_dtype=False)
        assert "material" in returned.columns
        assert returned["material"].is_unique
    assert target in df1.columns, "the calculated materials have no target property"
    assert pd.api.types.is_numeric_dtype(df1[target]) and df1[target].notna().all()
    # there are materials left to explore
    assert set(df2["material"]) - set(df1["material"])

    # the features of the calculated materials are available for the candidates
    features = [c for c in df1.columns if c not in ("material", "formula", target)]
    assert set(features) <= set(df2.columns)

    # the structures
    assert data3 is not None and isinstance(name3, str)
    if information.use_template_geometry:
        assert name3.endswith("geometry.in")
        saved = helper_mongodb.load_content_from_db("template.geometry.in", session_id)
        assert saved == content3, "the template is not saved in the project"
        template = base64.decodebytes(content3.encode("utf8").split(b";base64,")[1]).decode("utf8")
        template_atoms = sorted(
            line.split()[-1][1:-1]
            for line in template.splitlines()
            if line.split()
            and line.split()[0] in ("atom", "atom_frac")
            and line.split()[-1].startswith("[")
        )
        assert template_atoms, "the template has no template atoms"
        for atom in template_atoms:
            for df in (df1, df2):
                assert atom in df.columns, f"no column for the template atom {atom}"
                # the columns of the template atoms contain known elements
                for element in df[atom].unique():
                    get_atomic_feature(element, "atomic_r_s")
    else:
        assert name3.endswith(".db")
        assert "formula" in df1.columns and "formula" in df2.columns
        saved = helper_mongodb.load_large_content_from_db("structural_database.db", session_id)
        assert saved is not None, "the structural database is not saved in the project"
