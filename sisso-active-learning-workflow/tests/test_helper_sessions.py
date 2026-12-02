# tests/test_helper_sessions.py
import pytest

import sisso_active_learning_workflow.helper.helper_mongodb as helper_mongodb
import sisso_active_learning_workflow.helper.helper_sessions as sessions
from sisso_active_learning_workflow.helper.sisso_subpackages import save_file

VALID = [
    "my-project",
    "Project_1.v2",
    "demo-session-cohesive-energy-10ca9e35-efdc-432f-b7c5-5523f7508182",
    "flows_across_all_sessions",
    "a" * 128,
]
INVALID = [
    "",
    "../other-project",
    "..",
    ".hidden",
    "a/b",
    "a\\b",
    "/etc/passwd",
    "name with spaces",
    "new\nline",
    "a" * 129,
    None,
    123,
    # a query operator instead of a name would match the projects of other users
    {"$ne": None},
    ["a"],
]


@pytest.mark.parametrize("session_id", VALID)
def test_valid_session_ids(session_id):
    assert sessions.is_valid_session_id(session_id)
    assert sessions.validate_session_id(session_id) == session_id


@pytest.mark.parametrize("session_id", INVALID)
def test_invalid_session_ids(session_id):
    assert not sessions.is_valid_session_id(session_id)
    with pytest.raises(ValueError, match="Invalid project name"):
        sessions.validate_session_id(session_id)


def test_upload_directory_stays_in_the_uploads_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(sessions.tempfile, "gettempdir", lambda: str(tmp_path))
    root = tmp_path / "sisso_active_learning_workflow_files/project/app_uploaded_files"

    assert sessions.get_upload_directory("my-project") == root / "my-project"
    for session_id in INVALID:
        with pytest.raises(ValueError):
            sessions.get_upload_directory(session_id)


def test_save_file_rejects_invalid_session_id(tmp_path, monkeypatch):
    monkeypatch.setattr(sessions.tempfile, "gettempdir", lambda: str(tmp_path))
    with pytest.raises(ValueError):
        save_file("data:text/plain;base64,QUJD", "file.txt", "../../outside")
    assert list(tmp_path.iterdir()) == []


# ----------------------------------------------------------------
# The database helpers refuse invalid session ids before any query
# ----------------------------------------------------------------
@pytest.fixture
def no_database(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("the database must not be accessed")

    monkeypatch.setattr(helper_mongodb, "get_running_data_collection", fail)
    monkeypatch.setattr(helper_mongodb.gridfs, "GridFS", fail)


@pytest.mark.usefixtures("no_database")
@pytest.mark.parametrize("session_id", [{"$ne": None}, "../other-project", None])
def test_database_helpers_reject_invalid_session_ids(session_id, tmp_path):
    calls = [
        lambda: helper_mongodb.save_df_in_db(None, "df", session_id),
        lambda: helper_mongodb.load_df_from_db("df", session_id),
        lambda: helper_mongodb.save_content_in_db({}, "content", session_id),
        lambda: helper_mongodb.load_content_from_db("workflow_state.json", session_id),
        lambda: helper_mongodb.save_large_content_in_db(b"", "big", session_id),
        lambda: helper_mongodb.load_large_content_from_db("big", session_id),
        lambda: helper_mongodb.save_gz_as_bson(str(tmp_path / "f.gz"), 0, "job", session_id),
        lambda: helper_mongodb.write_aimsoutgz_in_tempfile(str(tmp_path / "a"), session_id),
        lambda: helper_mongodb.write_sissomodels_in_tempfile(str(tmp_path / "s"), session_id),
        lambda: helper_mongodb.write_datafilesgz_in_tempfile(str(tmp_path / "d"), session_id),
    ]
    for call in calls:
        with pytest.raises(ValueError, match="Invalid project name"):
            call()
