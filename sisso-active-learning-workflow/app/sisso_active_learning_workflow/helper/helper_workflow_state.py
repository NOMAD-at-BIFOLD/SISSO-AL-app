# ------------------------------------------------------------
# Recovery of the workflow state after a failed step
# ------------------------------------------------------------
#
# The long-running steps (model training, an iteration of the active learning)
# mark the project as "running" in its workflow state before they start, and
# the pages disable their buttons while a step is running. If a step fails,
# the state has to be set back, otherwise the project is blocked forever.

from contextlib import contextmanager

from sisso_active_learning_workflow.helper.helper_mongodb import (
    load_content_from_db,
    save_content_in_db,
)

_MAX_MESSAGE_LENGTH = 500


def get_step_error(workflow_state, step):
    """
    Get the message of the error of the last run of a step, or None.

    Parameters:
        workflow_state (dict): The workflow state of the project.
        step (str): Name of the step, as given to `reset_state_on_failure`.
    """
    error = (workflow_state or {}).get("error")
    if error is None or error.get("step") != step:
        return None
    return error.get("message")


@contextmanager
def reset_state_on_failure(session_id, step, state_on_failure, **flags_on_failure):
    """
    Run a step of the workflow; if it fails, unblock the project and record the error.

    On entry, the error of the previous run is removed from the workflow state.
    If the step raises an exception, the workflow state of the project is set to
    `state_on_failure` (and `flags_on_failure` are set in it), the error is saved
    in the workflow state to be shown by the page, and the exception is raised again.

    Parameters:
        session_id (str): Unique session identifier (the project name).
        step (str): Name of the step, e.g. "model_training".
        state_on_failure (str): The state the project is put in if the step fails.
        flags_on_failure: Other values of the workflow state to set on failure.
    """
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    if workflow_state is not None and "error" in workflow_state:
        del workflow_state["error"]
        save_content_in_db(workflow_state, "workflow_state.json", session_id)
    try:
        yield
    except Exception as exception:
        # the step may have changed the workflow state: take the saved one
        workflow_state = load_content_from_db("workflow_state.json", session_id) or {}
        workflow_state["state"] = state_on_failure
        workflow_state.update(flags_on_failure)
        message = f"{type(exception).__name__}: {exception}"
        workflow_state["error"] = {"step": step, "message": message[:_MAX_MESSAGE_LENGTH]}
        save_content_in_db(workflow_state, "workflow_state.json", session_id)
        raise
