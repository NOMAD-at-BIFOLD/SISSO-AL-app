# ------------------------------------------------------------
# Project names (session ids) and the folders of the projects
# ------------------------------------------------------------
#
# The session id is provided by the user and is sent back by the browser with
# every request. It is used in the paths of the files of the project and in the
# database queries, so it has to be validated before any use.

import re
import tempfile
from pathlib import Path

SESSION_ID_RULES = (
    "A project name can contain only letters, digits, underscores, hyphens "
    "and dots, it can not start with a dot, and it can not be longer than "
    "128 characters."
)

_SESSION_ID_PATTERN = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,127}")


def is_valid_session_id(session_id):
    """Check if the session id is a string that is safe to use in paths and queries."""
    return (
        isinstance(session_id, str)
        and _SESSION_ID_PATTERN.fullmatch(session_id) is not None
    )


def validate_session_id(session_id):
    """
    Return the session id if it is valid, raise ValueError otherwise.

    Parameters:
        session_id (str): Unique session identifier (the project name).
    """
    if not is_valid_session_id(session_id):
        raise ValueError(f"Invalid project name. {SESSION_ID_RULES}")
    return session_id


def get_upload_directory(session_id):
    """
    Get the session-specific directory for the files of the project.

    Parameters:
        session_id (str): Unique session identifier (the project name).

    Returns:
        Path: The directory of the project (it is not created here).
    """
    return (
        Path(tempfile.gettempdir())
        / "sisso_active_learning_workflow_files/project/app_uploaded_files"
        / validate_session_id(session_id)
    )
