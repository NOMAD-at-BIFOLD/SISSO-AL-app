import os
import base64
from pathlib import Path
import pytest

from sisso_active_learning_workflow.helper.sisso_subpackages import (
    SISSOSubPackage,
    save_file,
    encode_file_to_base64,
)

# ------------------------------
# Tests for the SISSOSubPackage
# ------------------------------

def test_sissosubpackage_dataclass_and_methods():
    """
    Verify that the dataclass stores attributes correctly and that its stub methods return None.
    """
    example_path = Path("/dummy/path")
    pkg = SISSOSubPackage(
        name="pkg",
        demo_name="demo",
        target_name="target",
        description="desc",
        input_demo_session_label="label",
        description_md_1="md1",
        description_md_upload="upload_md",
        description_md_featurizing="feat_md",
        default_atomic_features_list=["a1", "a2"],
        default_preload_user_provided_features_list=["p1"],
        description_md_model_training="train_md",
        description_md_active_learning="al_md",
        example_path=example_path,
        use_template_geometry=True,
        acquisition_max=False,
        MLI_range=[0.0, 1.0],
        plot_texts={"key": "val"},
    )
    # Check attributes
    assert pkg.name == "pkg"
    assert pkg.example_path == example_path
    assert pkg.use_template_geometry is True
    assert pkg.MLI_range == [0.0, 1.0]
    # the optional fields have defaults
    assert pkg.max_uncertainty is None
    # Stub methods should return None
    assert pkg.auto_load_demo_example("sess") is None
    assert pkg.update_active_learning_goal([], [1.0], 2.0) is None
    assert pkg.query_new_material_submit_flow() is None
    assert pkg.query_new_material_output() is None

# -----------------------------------------
# Tests for save_file and file encoding
# -----------------------------------------

@pytest.fixture(autouse=True)
def isolate_tempdir(tmp_path, monkeypatch):
    """
    Monkeypatch tempfile.gettempdir() to point inside tmp_path so we don't write to real /tmp.
    """
    # The module uses tempfile.gettempdir(), so patch that
    import sisso_active_learning_workflow.helper.helper_sessions as sessions
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.setattr(sessions.tempfile, "gettempdir", lambda: str(tmp_path))
    return tmp_path


def test_save_file_creates_and_writes(tmp_path):
    # Prepare upload directory structure
    session_id = "sess123"
    UPLOAD_DIRECTORY = (
        tmp_path
        / "sisso_active_learning_workflow_files"
        / "project"
        / "app_uploaded_files"
        / session_id
    )
    UPLOAD_DIRECTORY.mkdir(parents=True)

    # Create sample binary data and its base64 form
    original = b"hello world"
    b64 = base64.b64encode(original).decode("utf-8")
    # Dash style content prefix
    content = f"data:;base64,{b64}"

    # Call save_file
    save_file(content, name="test.bin", session_id=session_id)

    # Verify file written correctly
    out_path = UPLOAD_DIRECTORY / "test.bin"
    assert out_path.exists(), f"File {out_path} was not created"
    assert out_path.read_bytes() == original


def test_save_file_accepts_bytes(tmp_path):
    # content loaded back from the database (GridFS) is bytes
    session_id = "sess_bytes"
    upload_dir = (
        tmp_path
        / "sisso_active_learning_workflow_files"
        / "project"
        / "app_uploaded_files"
        / session_id
    )
    upload_dir.mkdir(parents=True)
    raw = b"\x00\x01binary"
    content = b"data:application/octet-stream;base64," + base64.b64encode(raw)

    save_file(content, name="structural_database.db", session_id=session_id)

    assert (upload_dir / "structural_database.db").read_bytes() == raw


def test_encode_file_to_base64(tmp_path):
    # Create a small file
    f = tmp_path / "data.txt"
    data = b"\x00\xFFabc"
    f.write_bytes(data)

    # Encode
    encoded = encode_file_to_base64(str(f))
    expected = base64.b64encode(data).decode("utf-8")
    assert encoded == expected
