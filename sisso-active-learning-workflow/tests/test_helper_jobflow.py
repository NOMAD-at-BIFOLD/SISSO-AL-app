# tests/test_helper_jobflow.py
from types import SimpleNamespace

import pytest

import sisso_active_learning_workflow.helper.helper_jobflow as helper_jobflow
import sisso_active_learning_workflow.helper.helper_atomate2_eos as helper_eos


# ----------------------------------------------------------------
# The jobflow-remote project is taken from the settings
# ----------------------------------------------------------------
@pytest.mark.parametrize("project_name", [None, "my_project"])
def test_project_from_settings(monkeypatch, project_name):
    requested = {}

    class FakeConfigManager:
        def get_project(self, name=None):
            requested["project"] = name
            return "project"

    def fake_get_jobstore(project_name=None):
        requested["jobstore"] = project_name
        return "jobstore"

    monkeypatch.setattr(helper_jobflow, "ConfigManager", FakeConfigManager)
    monkeypatch.setattr(helper_jobflow.jobflow_remote, "get_jobstore", fake_get_jobstore)
    monkeypatch.setattr(helper_jobflow.SETTINGS, "JOBFLOW_PROJECT", project_name)

    assert helper_jobflow.get_project() == "project"
    assert helper_jobflow.get_jobstore() == "jobstore"
    assert requested == {"project": project_name, "jobstore": project_name}


# ----------------------------------------------------------------
# Fakes for the job controller and the project of the app
# ----------------------------------------------------------------
class FakeJobController:
    def __init__(self, run_dirs):
        self.run_dirs = run_dirs

    def get_job_info(self, uuid):
        return SimpleNamespace(
            worker="worker",
            run_dir=str(self.run_dirs[uuid]),
            state=SimpleNamespace(name="COMPLETED"),
        )


@pytest.fixture
def finished_flow(tmp_path, monkeypatch):
    run_dirs = {}
    for uuid in ["u1", "u2"]:
        run_dirs[uuid] = tmp_path / "run" / uuid
        run_dirs[uuid].mkdir(parents=True)
        (run_dirs[uuid] / "aims.out.gz").write_bytes(uuid.encode())
    monkeypatch.setattr(helper_eos, "get_job_controller", lambda: FakeJobController(run_dirs))
    return {
        "job_names": ["Relaxation calculation 1", "some other job"],
        "job_uuids": ["u1", "u2"],
    }


def test_str_jobflow_status(finished_flow):
    table = helper_eos.str_jobflow_status(finished_flow)
    assert "Relaxation calculation 1" in table
    assert "COMPLETED" in table


class FakeHost:
    """Stands in for the host of a jobflow-remote worker."""

    def __init__(self):
        self.calls = []

    def connect(self):
        self.calls.append("connect")

    def get(self, src, dst):
        self.calls.append(("get", src, dst))

    def close(self):
        self.calls.append("close")


def test_copy_aims_file_uses_worker_host(finished_flow, tmp_path, monkeypatch):
    host = FakeHost()
    project = SimpleNamespace(workers={"worker": SimpleNamespace(get_host=lambda: host)})
    monkeypatch.setattr(helper_eos, "get_project", lambda: project)

    out = tmp_path / "out"
    helper_eos.copy_jobflow_aims_file(finished_flow, str(out))

    # only the outputs of the relaxation jobs are copied
    assert host.calls[0] == "connect"
    assert len(host.calls) == 3
    _, src, dst = host.calls[1]
    assert src.endswith("u1/aims.out.gz")
    assert dst == str(out / "Relaxation calculation 1" / "aims.out.gz")
    assert host.calls[-1] == "close"


def test_copy_aims_file_closes_host_on_error(finished_flow, tmp_path, monkeypatch):
    class FailingHost(FakeHost):
        def get(self, src, dst):
            raise OSError("no such file")

    host = FailingHost()
    project = SimpleNamespace(workers={"worker": SimpleNamespace(get_host=lambda: host)})
    monkeypatch.setattr(helper_eos, "get_project", lambda: project)

    with pytest.raises(OSError):
        helper_eos.copy_jobflow_aims_file(finished_flow, str(tmp_path / "out"))
    assert host.calls[-1] == "close"


def test_copy_aims_file_local_worker(finished_flow, tmp_path, monkeypatch):
    # a real local worker of jobflow-remote copies the files on this machine
    from jobflow_remote.config.base import LocalWorker

    worker = LocalWorker(scheduler_type="shell", work_dir=str(tmp_path / "work"))
    project = SimpleNamespace(workers={"worker": worker})
    monkeypatch.setattr(helper_eos, "get_project", lambda: project)

    out = tmp_path / "out"
    helper_eos.copy_jobflow_aims_file(finished_flow, str(out))

    assert (out / "Relaxation calculation 1" / "aims.out.gz").read_bytes() == b"u1"
    assert not (out / "some other job").exists()
