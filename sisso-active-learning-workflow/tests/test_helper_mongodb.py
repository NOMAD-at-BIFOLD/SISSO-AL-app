import tarfile
from datetime import datetime, timedelta

import pandas as pd
import pytest

mongomock = pytest.importorskip("mongomock")
import mongomock.gridfs

import sisso_active_learning_workflow.helper.helper_mongodb as helper_mongodb

# -- Autouse fixture: an empty in-memory MongoDB (mongomock) for every test --

@pytest.fixture(autouse=True)
def patch_db_and_fs(monkeypatch):
    mongomock.gridfs.enable_gridfs_integration()
    db = mongomock.MongoClient()["test-sisso-active-learning"]
    monkeypatch.setattr(helper_mongodb, "db", db)

    # the collection used by the helpers
    return helper_mongodb.get_running_data_collection()

# -- Tests for DataFrame helper functions --

def test_save_and_load_df():
    df = pd.DataFrame({"x": [1,2,3], "y": ["a","b","c"]})
    helper_mongodb.save_df_in_db(df, name="df1", session_id="sess")
    loaded = helper_mongodb.load_df_from_db("df1", "sess")
    pd.testing.assert_frame_equal(df, loaded)

    # Non-existent → None
    assert helper_mongodb.load_df_from_db("nope", "sess") is None

def test_save_df_overwrites(patch_db_and_fs):
    helper_mongodb.save_df_in_db(pd.DataFrame({"x": [1, 2, 3]}), name="df1", session_id="sess")
    df = pd.DataFrame({"x": [4], "z": [5.5]})
    helper_mongodb.save_df_in_db(df, name="df1", session_id="sess")

    pd.testing.assert_frame_equal(helper_mongodb.load_df_from_db("df1", "sess"), df)
    # the document is replaced, not duplicated
    assert patch_db_and_fs.count_documents({"name": "df1", "session_id": "sess"}) == 1

def test_sessions_are_isolated():
    helper_mongodb.save_content_in_db({"owner": "a"}, name="state", session_id="sess_a")
    helper_mongodb.save_content_in_db({"owner": "b"}, name="state", session_id="sess_b")
    helper_mongodb.save_df_in_db(pd.DataFrame({"x": [1]}), name="df", session_id="sess_a")

    assert helper_mongodb.load_content_from_db("state", "sess_a") == {"owner": "a"}
    assert helper_mongodb.load_content_from_db("state", "sess_b") == {"owner": "b"}
    assert helper_mongodb.load_df_from_db("df", "sess_b") is None

def test_save_and_load_content():
    obj = {"foo": 42}
    helper_mongodb.save_content_in_db(obj, name="js1", session_id="sess")
    assert helper_mongodb.load_content_from_db("js1", "sess") == obj

    # Missing → None
    assert helper_mongodb.load_content_from_db("missing", "sess") is None

    # Saving again replaces the content
    helper_mongodb.save_content_in_db(["a", "list"], name="js1", session_id="sess")
    assert helper_mongodb.load_content_from_db("js1", "sess") == ["a", "list"]

def test_save_and_load_content_with_tags():
    helper_mongodb.save_content_in_db("first", name="doc", session_id="sess", tags={"kind": 1})
    helper_mongodb.save_content_in_db("second", name="doc", session_id="sess", tags={"kind": 2})

    assert helper_mongodb.load_content_from_db("doc", "sess", tags={"kind": 1}) == "first"
    assert helper_mongodb.load_content_from_db("doc", "sess", tags={"kind": 2}) == "second"
    assert helper_mongodb.load_content_from_db("doc", "sess", tags={"kind": 3}) is None

# -- Tests for GridFS large‐content helpers --

def test_save_and_load_large_content():
    helper_mongodb.save_large_content_in_db(b"bytes_data", name="big1", session_id="sess")
    loaded = helper_mongodb.load_large_content_from_db("big1", "sess")
    assert loaded == b"bytes_data"

    # Missing → None
    assert helper_mongodb.load_large_content_from_db("nope", "sess") is None
    assert helper_mongodb.load_large_content_from_db("big1", "other") is None

    # Saving again replaces the file
    helper_mongodb.save_large_content_in_db(b"new_data", name="big1", session_id="sess")
    assert helper_mongodb.load_large_content_from_db("big1", "sess") == b"new_data"

def test_large_content_text_is_stored_as_bytes():
    # the upload component sends the files as text (data URLs)
    content = "data:application/octet-stream;base64,QUJD"
    helper_mongodb.save_large_content_in_db(content, name="structural_database.db", session_id="sess")
    loaded = helper_mongodb.load_large_content_from_db("structural_database.db", "sess")
    assert loaded == content.encode("utf-8")

# -- Test saving a .gz file as BSON document --

def test_save_gz_as_bson(tmp_path, patch_db_and_fs, capsys):
    gz = tmp_path / "test.gz"
    content = b"hello gz"
    gz.write_bytes(content)

    helper_mongodb.save_gz_as_bson(str(gz),
                                   iteration=7,
                                   jobtype="jt",
                                   session_id="sess")

    assert patch_db_and_fs.count_documents({}) == 1
    doc = patch_db_and_fs.find_one({"session_id": "sess"})
    assert doc["filename"] == "test.gz"
    assert doc["iteration"] == 7
    assert doc["jobtype"] == "jt"
    assert doc["session_id"] == "sess"
    assert bytes(doc["data"]) == content
    assert "uploadDate" in doc

    captured = capsys.readouterr()
    assert "File saved with _id:" in captured.out

# -- Test folder compression utility --

def test_create_targz(tmp_path):
    folder = tmp_path / "fodder"
    folder.mkdir()
    (folder / "a.txt").write_text("hi")

    out = tmp_path / "out.tar.gz"
    helper_mongodb.create_targz(str(folder), str(out))

    with tarfile.open(out, "r:gz") as tar:
        names = tar.getnames()
    assert "fodder/a.txt" in names

# -- Tests for the various "write_*_in_tempfile" functions --

def test_write_aimsoutgz(tmp_path, patch_db_and_fs):
    col = patch_db_and_fs
    col.insert_many([
        {"filename":"aims.out.gz","session_id":"sess","iteration":0,"jobtype":"A","data":b"ABCD"},
        {"filename":"aims.out.gz","session_id":"sess","iteration":1,"jobtype":"B","data":b"1234"},
        # documents of another session and of another kind are not exported
        {"filename":"aims.out.gz","session_id":"other","iteration":5,"jobtype":"C","data":b"no"},
        {"filename":"test.tar.gz","session_id":"sess","iteration":-1,"jobtype":"sisso_fit","data":b"no"},
    ])

    outdir = tmp_path / "aimsdir"
    helper_mongodb.write_aimsoutgz_in_tempfile(str(outdir), "sess")

    # verify files on disk
    assert (outdir/"0"/"A"/"aims.out.gz").read_bytes() == b"ABCD"
    assert (outdir/"1"/"B"/"aims.out.gz").read_bytes() == b"1234"
    assert sorted(p.name for p in outdir.iterdir()) == ["0", "1"]

    tgz = tmp_path/"fhiaims_output_folder.tar.gz"
    assert tgz.exists()
    with tarfile.open(tgz, "r:gz") as t:
        assert any("aims.out.gz" in n for n in t.getnames())

def test_write_sissomodels(tmp_path, patch_db_and_fs):
    col = patch_db_and_fs
    col.insert_many([
        {"session_id":"sess","jobtype":"sisso_fit","filename":"m1.txt","data":b"foo"},
        {"session_id":"sess","jobtype":"sisso_fit","filename":"m2.bin","data":b"bar"},
        # documents of another session and of another kind are not exported
        {"session_id":"other","jobtype":"sisso_fit","filename":"m3.bin","data":b"no"},
        {"session_id":"sess","jobtype":"A","filename":"aims.out.gz","data":b"no"},
    ])

    outdir = tmp_path / "smod"
    helper_mongodb.write_sissomodels_in_tempfile(str(outdir), "sess")

    assert (outdir / "m1.txt").read_bytes() == b"foo"
    assert (outdir / "m2.bin").read_bytes() == b"bar"
    assert sorted(p.name for p in outdir.iterdir()) == ["m1.txt", "m2.bin"]
    assert (tmp_path / "sissomodels.tar.gz").exists()

def test_write_datafilesgz(tmp_path, patch_db_and_fs):
    # Pre-save all expected CSV names
    df = pd.DataFrame({"a":[1,2]})
    session = "sess"
    for fn in [
        "candidate_materials_feature_0.csv",
        "candidate_materials_feature_run.csv",
        "calculated_materials_feature_0.csv",
        "calculated_materials_feature_run.csv"
    ]:
        helper_mongodb.save_df_in_db(df, fn, session)

    # Create the output dir **before** writing
    outdir = tmp_path / "dfout"
    outdir.mkdir(parents=True, exist_ok=True)

    helper_mongodb.write_datafilesgz_in_tempfile(str(outdir), session)

    # Check each CSV
    for fn in outdir.iterdir():
        if fn.suffix == ".csv":
            loaded = pd.read_csv(fn)
            pd.testing.assert_frame_equal(loaded, df)

    assert (tmp_path/"datafiles_folder.tar.gz").exists()

# -- Tests for save_j_id, starting from a clean slate --

def test_save_and_accumulate_j_id(patch_db_and_fs):
    # No prior "all_flows" in DB
    result1 = helper_mongodb.load_content_from_db("all_flows", "flows_across_all_sessions")
    assert result1 is None

    helper_mongodb.save_j_id(["ID1"])
    stored = helper_mongodb.load_content_from_db("all_flows", "flows_across_all_sessions")
    assert stored == {"j_ids": ["ID1"], "n_flows": 1}

    helper_mongodb.save_j_id(["ID2"])
    stored2 = helper_mongodb.load_content_from_db("all_flows", "flows_across_all_sessions")
    assert stored2 == {"j_ids": ["ID1", "ID2"], "n_flows": 2}

# -- Fixtures & test for get_total_compute_time_hours --

class DummyJobInfo:
    def __init__(self, start, end):
        self.start_time = start
        self.end_time = end

class DummyFlowInfo:
    def __init__(self, job_ids):
        self.job_ids = job_ids

class FakeController:
    def __init__(self, job_ids, durations):
        self._jids = job_ids
        self._durs = durations

    def get_flows_info(self, db_ids):
        return [DummyFlowInfo(self._jids)]

    def get_job_info(self, uuid):
        start, end = self._durs[uuid]
        return DummyJobInfo(start, end)

class FakeJobStore:
    def connect(self): pass

@pytest.fixture
def patch_jobflow(monkeypatch):
    # stub out the job controller and the job store
    now = datetime.utcnow()
    durations = {
        "j1": (now, now + timedelta(hours=1)),
        "j2": (now, now + timedelta(hours=2)),
    }
    jc = FakeController(job_ids=["j1","j2"], durations=durations)
    js = FakeJobStore()

    monkeypatch.setattr(helper_mongodb, "get_job_controller", lambda: jc)
    monkeypatch.setattr(helper_mongodb, "get_jobstore", lambda: js)

    # Pre-populate the "all_flows" entry
    helper_mongodb.save_content_in_db(
        {"j_ids": ["dummydb"], "n_flows": 1},
        "all_flows", "flows_across_all_sessions"
    )
    return jc, js

@pytest.mark.usefixtures("patch_jobflow")
def test_get_total_compute_time_hours():
    # Overhead: 10 min = 0.1667 h, plus jobs of 1h + 2h = 3h
    total = helper_mongodb.get_total_compute_time_hours()
    assert pytest.approx((10/60) + 3.0, rel=1e-3) == total
