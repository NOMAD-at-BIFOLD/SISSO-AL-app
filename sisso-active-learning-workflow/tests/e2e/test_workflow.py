# tests/e2e/test_workflow.py
"""
End-to-end tests of the app: the callbacks of the pages are called in the order
a user triggers them, from the creation of a project to the downloads.

The tests use the plugin in tests/e2e/plugins, an in-memory MongoDB (mongomock)
and SISSO++. FHI-aims is not needed: the target property of the new materials
is copied from the candidate materials.
"""
import base64
import gzip
import json
import sys
import tarfile
from pathlib import Path
from types import SimpleNamespace

import dash
import numpy as np
import pytest

mongomock = pytest.importorskip("mongomock")
import mongomock.gridfs

import sisso_active_learning_workflow.app as appmod
import sisso_active_learning_workflow.helper.helper_mongodb as helper_mongodb
import sisso_active_learning_workflow.helper.helper_sessions as helper_sessions
from sisso_active_learning_workflow.helper.helper_sisso_subpackages import (
    get_subpackage_information,
    list_subpackages,
)
from sisso_active_learning_workflow.helper.sisso import SISSOPP_AVAILABLE

pytestmark = pytest.mark.skipif(not SISSOPP_AVAILABLE, reason="sissopp is not installed")

PLUGIN = "module_e2e_test"
SISSO_PARAMETERS = (2, 10, 1, 1, ["add", "sub", "mult", "div"])


def page(name):
    """The module of a page of the app."""
    module_name = next(
        p["module"] for p in dash.page_registry.values() if p["module"].endswith(name)
    )
    return sys.modules[module_name]


class TriggeredContext:
    """Stands in for dash.callback_context outside of a callback request."""

    triggered_id = None


@pytest.fixture
def app_env(tmp_path, monkeypatch):
    """The app with an empty in-memory database and an empty folder for the projects."""
    assert PLUGIN in list_subpackages
    mongomock.gridfs.enable_gridfs_integration()
    monkeypatch.setattr(helper_mongodb, "db", mongomock.MongoClient()["e2e-test"])
    monkeypatch.setattr(helper_sessions.tempfile, "gettempdir", lambda: str(tmp_path))
    for name in ["start", "upload", "model_training"]:
        for attribute in ["callback_context", "ctx"]:
            if hasattr(page(name), attribute):
                monkeypatch.setattr(page(name), attribute, TriggeredContext)
    np.random.seed(0)

    def call(callback, *args, triggered_id=None):
        TriggeredContext.triggered_id = triggered_id
        with appmod.server.test_request_context("/dash/"):
            return callback(*args)

    return call


def data_url(text):
    return "data:text/plain;base64," + base64.b64encode(text.encode("utf8")).decode("utf8")


def workflow_state(session_id):
    return helper_mongodb.load_content_from_db("workflow_state.json", session_id)


def test_demo_project(app_env):
    call = app_env
    plugin = get_subpackage_information(PLUGIN)

    data, text, _, href = call(
        page("start").save_demo_session, 1, plugin.demo_name, triggered_id="load_demo_session_button"
    )
    session_id = data["session_id"]
    assert session_id.startswith(plugin.demo_name + "-")
    assert href.endswith("/upload")
    assert data["subpackage_name"] == plugin.name

    # the upload page loads the example of the plugin and disables the uploads
    text, data, disable_1, disable_2, disable_3, disable_next = call(
        page("upload").update_output, *[None] * 9, data
    )
    assert "We found 24 materials in the calculated materials spreadsheet" in text
    assert "We found 24 materials in the candidate materials spreadsheet" in text
    assert "[A][B]O3" in text
    assert (disable_1, disable_2, disable_3, disable_next) == (True, True, True, False)
    assert data["upload_finish"] is True
    assert call(page("upload").update_session_id, data) == plugin.description_md_upload

    # the demo project can be loaded again by its name
    _, text, disabled, _ = call(
        page("start").save_session_id_2, 0, session_id, triggered_id="input_session_id_2"
    )
    assert "We found an ongoing session" in text and disabled is False


def test_new_project_workflow(app_env, tmp_path):
    call = app_env
    plugin_module = sys.modules[type(get_subpackage_information(PLUGIN)).__module__]
    plugin = plugin_module.information
    target = plugin.target_name
    session_id = "e2e-project"
    project_dir = helper_sessions.get_upload_directory(session_id)

    # ------------------------------------------------------------
    # Start page: create a new project
    # ------------------------------------------------------------
    start = page("start")
    _, text, disabled, _ = call(
        start.save_session_id, 0, "../e2e-project", plugin.name, triggered_id="input_session_id"
    )
    assert "A project name can contain only" in text and disabled is True
    _, text, disabled, _ = call(
        start.save_session_id, 0, session_id, plugin.name, triggered_id="input_session_id"
    )
    assert "start a new project" in text and disabled is False
    data, _, _, href = call(
        start.save_session_id, 1, session_id, plugin.name, triggered_id="new_session_button"
    )
    assert href.endswith("/upload")
    assert data["session_id"] == session_id and data["target_property"] == target
    assert workflow_state(session_id)["state"] == "uploading"
    # the navigation: only the upload page is enabled so far
    assert call(appmod.print_session_id, data)[1:] == (False, True, True, True, False)

    # ------------------------------------------------------------
    # Upload page: two spreadsheets and the template geometry
    # ------------------------------------------------------------
    upload = page("upload")
    df_calculated, df_candidate = plugin_module.make_dataset()
    content_1 = data_url(df_calculated.to_csv(index=False))
    content_2 = data_url(df_candidate.to_csv(index=False))
    content_3 = data_url(plugin_module.TEMPLATE_GEOMETRY)

    text, data, *_, disable_next = call(
        upload.update_output,
        content_1, "calculated.csv", None, None, None, None, None, None, None, data,
        triggered_id="upload-data",
    )
    assert "We found 24 materials in the calculated materials spreadsheet" in text
    assert "candidate materials spreadsheet not yet uploaded" in text
    assert disable_next is True
    text, data, *_, disable_next = call(
        upload.update_output,
        content_1, "calculated.csv", None, content_2, "candidates.csv", None, None, None, None, data,
        triggered_id="upload-data-2",
    )
    assert "template geometry file not yet uploaded" in text and disable_next is True
    text, data, *_, disable_next = call(
        upload.update_output,
        content_1, "calculated.csv", None, content_2, "candidates.csv", None,
        content_3, "template.geometry.in", None, data,
        triggered_id="upload-data-3",
    )
    assert "We found template geometry.in with the formula [A][B]O3" in text
    assert "You have uploaded all the necessary information" in text
    assert disable_next is False and data["upload_finish"] is True
    assert (project_dir / "template.geometry.in").read_text() == plugin_module.TEMPLATE_GEOMETRY

    # ------------------------------------------------------------
    # Featurizing page: user provided and atomic features
    # ------------------------------------------------------------
    featurizing = page("featurizing")
    content, info = call(featurizing.render_content, 0, data)
    assert info == "" and content is not dash.no_update
    call(
        featurizing.select_features,
        [{"feature": "atomic_ea", "description": ""}],
        [{"feature": "x1"}, {"feature": "x2"}],
        data,
    )
    _, data, href = call(featurizing.add_features, 1, data)
    assert href.endswith("/model_training")
    assert data["featurizing_finish"] is True
    features = ["x1", "x2", "A_atomic_ea", "B_atomic_ea"]
    sisso_setting = helper_mongodb.load_content_from_db("sisso_run.json", session_id)
    assert sisso_setting["feature_columns"] == features
    df = helper_mongodb.load_df_from_db("calculated_materials_feature_0.csv", session_id)
    assert set(features) <= set(df.columns) and df[features].notna().all().all()

    # ------------------------------------------------------------
    # Model training page: train the SISSO model
    # ------------------------------------------------------------
    training = page("model_training")
    content, info = call(training.render_content, 0, data)
    assert info == "" and content is not dash.no_update
    _, disable_next = call(training.test_sisso, 1, *SISSO_PARAMETERS, data)
    assert disable_next is False
    assert workflow_state(session_id)["state"] == "test_sisso_finish"
    report = helper_mongodb.load_content_from_db("text_test_sisso.json", session_id)
    assert "SISSO Model Report" in report
    # the target is a linear function of x1 and x2, so the model is (almost) exact
    df_sisso = helper_mongodb.load_df_from_db("df_test_sisso.json", session_id)
    assert np.abs(df_sisso["Ref value"] - df_sisso["SISSO value"]).max() < 1e-6
    content, disabled, button = call(
        training.update_test_sisso_status, 1, 2, 10, 1, 1, data,
        triggered_id="check-job-status-interval-component-test-sisso",
    )
    assert disabled is False and button == "Model Training"
    data, href = call(training.next_step, 1, data)
    assert href.endswith("/active_learning") and data["test_finish"] is True
    # all the pages are enabled in the navigation now
    assert call(appmod.print_session_id, data)[1:] == (False, False, False, False, False)

    # ------------------------------------------------------------
    # Active learning page: acquire new materials
    # ------------------------------------------------------------
    active_learning = page("active_learning")
    *_, disabled, button = call(active_learning.update_job_status, 0, data)
    assert disabled is False and button == "next material"

    strategies = [("Random", 0.01), ("EI", 0.01), ("UCB", 0.5), ("PI", 0.0), ("MLI", 0.5)]
    picked = []
    for step, (strategy, exploration) in enumerate(strategies, start=1):
        call(active_learning.update_output, 1, strategy, "Copy", exploration, data)

        assert workflow_state(session_id)["state"] == "FHIaims_finish"
        df_run = helper_mongodb.load_df_from_db("calculated_materials_feature_run.csv", session_id)
        df_left = helper_mongodb.load_df_from_db("candidate_materials_feature_run.csv", session_id)
        assert len(df_run) == 24 + step and len(df_left) == 24 - step
        new = df_run.iloc[-1]
        picked.append(new["material"])
        assert new["acquisition_strategy"] == strategy
        assert new["active_learning_iteration"] == step - 1
        # the property of the new material is copied from the candidates
        expected = df_candidate.set_index("material").loc[new["material"], target]
        assert new[target] == pytest.approx(expected)
        assert new["material"] not in set(df_left["material"])
        # the geometry of the new material is created from the template
        geometry = (project_dir / f"fhiaims_folder/{step - 1}/geometry.in").read_text()
        assert f" {new['A']}\n" in geometry and f" {new['B']}\n" in geometry
        *_, disabled, button = call(active_learning.update_job_status, step, data)
        assert disabled is False and button == "next material"

    assert len(set(picked)) == len(strategies)
    # with the exact model the model-based strategies pick the best candidates
    best = df_candidate.sort_values(target, ascending=False)["material"].tolist()
    assert picked[1] == next(m for m in best if m != picked[0])

    # several iterations at once
    call(active_learning.update_output_multi, 1, "Random", "Copy", 0.01, 2, data)
    state = helper_mongodb.load_content_from_db("state.json", session_id)
    assert state["istep"] == len(strategies) + 2
    goals = state["active learning goal"]
    assert len(goals) == state["istep"]
    df_run = helper_mongodb.load_df_from_db("calculated_materials_feature_run.csv", session_id)
    new_values = df_run[df_run["active_learning_iteration"] >= 0][target]
    assert goals[-1] == int((new_values > plugin_module.GOAL_THRESHOLD).sum())
    assert goals == sorted(goals)

    # ------------------------------------------------------------
    # Downloads page
    # ------------------------------------------------------------
    downloads = page("downloads")
    call(downloads.update_data_files, 1, data)
    with tarfile.open(project_dir / "datafiles_folder.tar.gz") as tar:
        assert "datafiles_folder/calculated_materials_feature_run.csv" in tar.getnames()
        assert "datafiles_folder/candidate_materials_feature_run.csv" in tar.getnames()
    call(downloads.update_sisso_models, 1, data)
    with tarfile.open(project_dir / "sissomodels.tar.gz") as tar:
        names = tar.getnames()
    # the first model and one ensemble of models per model-based acquisition
    assert "sissomodels/test.tar.gz" in names
    assert len([n for n in names if n.startswith("sissomodels/iter_")]) == 4
    call(downloads.update_aimsoutput, 1, data)
    assert (project_dir / "fhiaims_output_folder.tar.gz").is_file()

    # ------------------------------------------------------------
    # The project can be loaded again and is isolated from the others
    # ------------------------------------------------------------
    loaded, _, _, href = call(
        start.save_session_id_2, 1, session_id, triggered_id="load_session_button"
    )
    assert loaded["session_id"] == session_id and loaded["test_finish"] is True
    _, text, disabled, _ = call(
        start.save_session_id_2, 0, "another-project", triggered_id="input_session_id_2"
    )
    assert "can't find an ongoing session" in text and disabled is True
    assert sorted(p.name for p in project_dir.parent.iterdir()) == [session_id]


def test_failed_steps_do_not_block_the_project(app_env, monkeypatch):
    call = app_env
    plugin = get_subpackage_information(PLUGIN)
    training = page("model_training")
    active_learning = page("active_learning")
    status_trigger = "check-job-status-interval-component-test-sisso"

    # a demo project up to the selection of the features
    data, *_ = call(
        page("start").save_demo_session, 1, plugin.demo_name, triggered_id="load_demo_session_button"
    )
    session_id = data["session_id"]
    _, data, *_ = call(page("upload").update_output, *[None] * 9, data)
    call(
        page("featurizing").select_features,
        [{"feature": "atomic_ea", "description": ""}],
        [{"feature": "x1"}, {"feature": "x2"}],
        data,
    )
    _, data, _ = call(page("featurizing").add_features, 1, data)

    # ------------------------------------------------------------
    # The model training fails
    # ------------------------------------------------------------
    def broken_sisso(*args, **kwargs):
        raise RuntimeError("SISSO is broken")

    with monkeypatch.context() as patch:
        patch.setattr(training, "SISSORegressor", broken_sisso)
        with pytest.raises(RuntimeError, match="SISSO is broken"):
            call(training.test_sisso, 1, *SISSO_PARAMETERS, data)

    state = workflow_state(session_id)
    assert state["state"] == "featurizing" and state["test_finish"] is False
    # the page shows the error and the model can be trained again
    content, disabled, button = call(
        training.update_test_sisso_status, 1, 2, 10, 1, 1, data, triggered_id=status_trigger
    )
    assert "The model training has failed" in content.children
    assert "SISSO is broken" in content.children
    assert disabled is False and button == "Model Training"

    call(training.test_sisso, 1, *SISSO_PARAMETERS, data)
    state = workflow_state(session_id)
    assert state["state"] == "test_sisso_finish" and "error" not in state
    content, disabled, button = call(
        training.update_test_sisso_status, 1, 2, 10, 1, 1, data, triggered_id=status_trigger
    )
    assert disabled is False and button == "Model Training"
    data, _ = call(training.next_step, 1, data)

    # ------------------------------------------------------------
    # An iteration of the active learning fails
    # ------------------------------------------------------------
    def broken_ensemble(*args, **kwargs):
        raise RuntimeError("the ensemble is broken")

    def calculated_materials():
        return helper_mongodb.load_df_from_db("calculated_materials_feature_run.csv", session_id)

    for iterations_before, state_before in [(0, "test_sisso_finish"), (1, "FHIaims_finish")]:
        if iterations_before:
            call(active_learning.update_output, 1, "Random", "Copy", 0.01, data)
        n_before = len(calculated_materials())

        with monkeypatch.context() as patch:
            patch.setattr(active_learning, "sisso_ensemble", broken_ensemble)
            with pytest.raises(RuntimeError, match="the ensemble is broken"):
                call(active_learning.update_output, 1, "EI", "Copy", 0.01, data)

        # the project is back in the state before the iteration, with its data unchanged
        assert workflow_state(session_id)["state"] == state_before
        assert len(calculated_materials()) == n_before
        _, material, _, disabled, button = call(active_learning.update_job_status, 1, data)
        assert disabled is False and button == "next material"
        assert "has failed" in material[0].children and "the ensemble is broken" in material[0].children

    # the next iteration works and removes the error
    call(active_learning.update_output, 1, "EI", "Copy", 0.01, data)
    state = workflow_state(session_id)
    assert state["state"] == "FHIaims_finish" and "error" not in state
    assert len(calculated_materials()) == n_before + 1
    _, material, _, disabled, button = call(active_learning.update_job_status, 2, data)
    assert isinstance(material, str) and disabled is False


def test_fhi_aims_workflow_is_offered():
    from plotly.utils import PlotlyJSONEncoder

    layout = json.loads(json.dumps(page("active_learning").layout, cls=PlotlyJSONEncoder))

    def find(node):
        if isinstance(node, dict):
            if node.get("props", {}).get("id") == "input_calculation_method":
                return node["props"]["options"]
            node = list(node.values())
        if isinstance(node, list):
            for child in node:
                found = find(child)
                if found:
                    return found
        return None

    options = find(layout)
    assert [option["value"] for option in options] == ["Copy", "FHI-aims Workflow"]
    assert not any(option.get("disabled") for option in options)


def test_fhi_aims_calculation_method(app_env, monkeypatch):
    """An iteration with the FHI-aims Workflow method; the workflow itself is replaced."""
    call = app_env
    plugin = get_subpackage_information(PLUGIN)
    target = plugin.target_name
    active_learning = page("active_learning")

    # a demo project with a trained model
    data, *_ = call(
        page("start").save_demo_session, 1, plugin.demo_name, triggered_id="load_demo_session_button"
    )
    session_id = data["session_id"]
    project_dir = helper_sessions.get_upload_directory(session_id)
    _, data, *_ = call(page("upload").update_output, *[None] * 9, data)
    call(
        page("featurizing").select_features,
        [{"feature": "atomic_ea", "description": ""}],
        [{"feature": "x1"}, {"feature": "x2"}],
        data,
    )
    _, data, _ = call(page("featurizing").add_features, 1, data)
    call(page("model_training").test_sisso, 1, *SISSO_PARAMETERS, data)
    data, _ = call(page("model_training").next_step, 1, data)

    # the plugin submits a flow for the structure of the material and returns its result
    calculated_value = 12.345
    flow = SimpleNamespace(
        jobs=[
            SimpleNamespace(name="Relaxation calculation 1", uuid="uuid-1"),
            SimpleNamespace(name="Static calculation", uuid="uuid-2"),
        ]
    )
    submitted = []

    def submit_flow(atoms=None, formula=None, directory=None, session_id=None):
        submitted.append((atoms.get_chemical_formula(), str(directory), session_id))
        return flow

    def get_output(flow=None, formula=None, directory=None, session_id=None):
        assert flow is submitted_flow[0]
        return calculated_value

    submitted_flow = [flow]
    monkeypatch.setattr(plugin, "query_new_material_submit_flow", submit_flow)
    monkeypatch.setattr(plugin, "query_new_material_output", get_output)

    # the output files of the jobs are fetched from the worker
    def copy_jobflow_aims_file(job_state_info, local_folder):
        assert job_state_info["job_uuids"] == ["uuid-1", "uuid-2"]
        folder = Path(local_folder) / "Relaxation calculation 1"
        folder.mkdir(parents=True)
        with gzip.open(folder / "aims.out.gz", "wb") as file:
            file.write(b"Have a nice day.")

    monkeypatch.setattr(active_learning, "copy_jobflow_aims_file", copy_jobflow_aims_file)

    call(active_learning.update_output, 1, "Random", "FHI-aims Workflow", 0.01, data)

    # the flow was submitted for the structure created from the template
    df_run = helper_mongodb.load_df_from_db("calculated_materials_feature_run.csv", session_id)
    new = df_run.iloc[-1]
    assert len(submitted) == 1
    formula, directory, submitted_session = submitted[0]
    assert new["A"] in formula and new["B"] in formula and "O3" in formula
    assert directory == str(project_dir) and submitted_session == session_id
    # the calculated value is used instead of the one in the spreadsheet
    assert new[target] == pytest.approx(calculated_value)
    assert len(df_run) == 25
    state = workflow_state(session_id)
    assert state["state"] == "FHIaims_finish" and state["n_aims_calculations"] == 1
    assert helper_mongodb.load_content_from_db("job_state.json", session_id) == {
        "job_names": ["Relaxation calculation 1", "Static calculation"],
        "job_uuids": ["uuid-1", "uuid-2"],
    }
    _, _, job_status, disabled, button = call(active_learning.update_job_status, 1, data)
    assert "finished 1 FHI-aims" in job_status
    assert disabled is False and button == "next material"

    # the output of FHI-aims is saved in the project and can be downloaded
    call(page("downloads").update_aimsoutput, 1, data)
    with tarfile.open(project_dir / "fhiaims_output_folder.tar.gz") as tar:
        member = "fhiaims_output_folder/0/Relaxation calculation 1/aims.out.gz"
        assert member in tar.getnames()
        assert gzip.decompress(tar.extractfile(member).read()) == b"Have a nice day."


def test_failed_fhi_aims_calculation_does_not_block_the_project(app_env):
    # the plugin of the tests can not run FHI-aims: its workflow raises an error
    call = app_env
    plugin = get_subpackage_information(PLUGIN)
    active_learning = page("active_learning")
    data, *_ = call(
        page("start").save_demo_session, 1, plugin.demo_name, triggered_id="load_demo_session_button"
    )
    session_id = data["session_id"]
    _, data, *_ = call(page("upload").update_output, *[None] * 9, data)
    call(
        page("featurizing").select_features,
        [{"feature": "atomic_ea", "description": ""}],
        [{"feature": "x1"}, {"feature": "x2"}],
        data,
    )
    _, data, _ = call(page("featurizing").add_features, 1, data)
    call(page("model_training").test_sisso, 1, *SISSO_PARAMETERS, data)
    data, _ = call(page("model_training").next_step, 1, data)

    with pytest.raises(NotImplementedError):
        call(active_learning.update_output, 1, "Random", "FHI-aims Workflow", 0.01, data)

    assert workflow_state(session_id)["state"] == "test_sisso_finish"
    _, material, _, disabled, button = call(active_learning.update_job_status, 1, data)
    assert disabled is False and button == "next material"
    assert "has failed" in material[0].children

