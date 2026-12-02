# tests/test_sisso.py
import importlib
import importlib.util
import sys
import warnings

import pytest

import sisso_active_learning_workflow.helper.sisso as sisso


# ----------------------------------------------------------------
# Fixture: reload the module as if sissopp was not installed
# ----------------------------------------------------------------
@pytest.fixture
def sisso_without_sissopp(monkeypatch):
    # a None entry in sys.modules makes `import sissopp` raise ImportError
    for name in ["sissopp", "sissopp.sklearn", "sissopp.postprocess.load_models"]:
        monkeypatch.setitem(sys.modules, name, None)
    with pytest.warns(UserWarning, match="sissopp"):
        importlib.reload(sisso)
    yield sisso
    monkeypatch.undo()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        importlib.reload(sisso)


def test_missing_sissopp_is_reported(sisso_without_sissopp):
    assert sisso_without_sissopp.SISSOPP_AVAILABLE is False
    with pytest.raises(ImportError, match="conda-forge"):
        sisso_without_sissopp.SISSORegressor(n_dim=1)
    with pytest.raises(ImportError, match="conda-forge"):
        sisso_without_sissopp.load_model("model.dat")


def test_available_flag_matches_installation():
    assert sisso.SISSOPP_AVAILABLE is (importlib.util.find_spec("sissopp") is not None)
