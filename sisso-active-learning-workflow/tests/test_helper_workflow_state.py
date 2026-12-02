# tests/test_helper_workflow_state.py
import pytest

mongomock = pytest.importorskip("mongomock")

import sisso_active_learning_workflow.helper.helper_mongodb as helper_mongodb
from sisso_active_learning_workflow.helper.helper_workflow_state import (
    get_step_error,
    reset_state_on_failure,
)

SESSION = "sess"


@pytest.fixture(autouse=True)
def database(monkeypatch):
    monkeypatch.setattr(helper_mongodb, "db", mongomock.MongoClient()["test-workflow-state"])


def save_state(**workflow_state):
    helper_mongodb.save_content_in_db(workflow_state, "workflow_state.json", SESSION)


def load_state():
    return helper_mongodb.load_content_from_db("workflow_state.json", SESSION)


def test_successful_step_keeps_its_state():
    save_state(state="featurizing", test_finish=False)

    with reset_state_on_failure(SESSION, "model_training", "featurizing", test_finish=False):
        save_state(state="test_sisso_finish", test_finish=True)

    assert load_state() == {"state": "test_sisso_finish", "test_finish": True}


def test_failed_step_resets_the_state_and_records_the_error():
    save_state(state="featurizing", test_finish=True, other="kept")

    with pytest.raises(RuntimeError, match="SISSO crashed"):
        with reset_state_on_failure(SESSION, "model_training", "featurizing", test_finish=False):
            # the step marks the project as running, changes something, and fails
            save_state(state="test_sisso", test_finish=True, other="kept", new="value")
            raise RuntimeError("SISSO crashed")

    workflow_state = load_state()
    assert workflow_state["state"] == "featurizing"
    assert workflow_state["test_finish"] is False
    # what the step has saved before the failure is kept
    assert workflow_state["other"] == "kept" and workflow_state["new"] == "value"
    assert get_step_error(workflow_state, "model_training") == "RuntimeError: SISSO crashed"
    # the error belongs to this step only
    assert get_step_error(workflow_state, "active_learning") is None


def test_error_is_cleared_by_the_next_run():
    save_state(state="featurizing", error={"step": "model_training", "message": "old error"})

    with reset_state_on_failure(SESSION, "model_training", "featurizing"):
        assert get_step_error(load_state(), "model_training") is None

    assert "error" not in load_state()


def test_long_error_messages_are_truncated():
    save_state(state="featurizing")

    with pytest.raises(ValueError):
        with reset_state_on_failure(SESSION, "model_training", "featurizing"):
            raise ValueError("x" * 5000)

    assert len(get_step_error(load_state(), "model_training")) == 500


def test_get_step_error_without_a_state():
    assert get_step_error(None, "model_training") is None
    assert get_step_error({"state": "featurizing"}, "model_training") is None
