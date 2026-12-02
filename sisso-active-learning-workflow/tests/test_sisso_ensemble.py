# tests/test_sisso_ensemble.py
import numpy as np
import pandas as pd
import pytest

from sisso_active_learning_workflow.helper.helper import sisso_ensemble
from sisso_active_learning_workflow.helper.sisso import SISSOPP_AVAILABLE

pytestmark = pytest.mark.skipif(not SISSOPP_AVAILABLE, reason="sissopp is not installed")

N_TRAIN = 40
N_TEST = 12


def make_data(noise=0.0):
    """A synthetic regression: the target is a product of two of the three features."""
    rng = np.random.default_rng(0)
    X = pd.DataFrame(rng.uniform(1.0, 2.0, size=(N_TRAIN + N_TEST, 3)), columns=["a", "b", "c"])
    y = (2.0 * X["a"] * X["b"] + 0.5 + noise * rng.normal(size=len(X))).rename("target")
    return X.iloc[:N_TRAIN], y.iloc[:N_TRAIN], X.iloc[N_TRAIN:], y.iloc[N_TRAIN:]


def model_kwargs(workdir, n_bootstrap=4, iter_no=0):
    return {
        "opset": ["add", "sub", "mult", "div"],
        "desc_dim": 1,
        "max_rung": 1,
        "n_sis_select": 5,
        "n_residual": 1,
        "n_bootstrap": n_bootstrap,
        "workdir": str(workdir),
        "iter_no": iter_no,
    }


@pytest.fixture(autouse=True)
def fixed_seed():
    # the bootstrap samples are drawn with the global random generator of numpy
    np.random.seed(0)


# ----------------------------------------------------------------
# A target SISSO can find exactly: all the models of the ensemble agree
# ----------------------------------------------------------------
def test_exact_target(tmp_path):
    X_train, y_train, X_test, y_test = make_data()

    mean_pred, sigma = sisso_ensemble(X_train, y_train, X_test, model_kwargs(tmp_path))

    assert mean_pred.shape == (N_TEST,)
    assert sigma.shape == (N_TEST,)
    assert np.allclose(mean_pred, y_test.to_numpy(), atol=1e-8)
    assert np.all(sigma >= 0) and np.all(sigma < 1e-8)


# ----------------------------------------------------------------
# A noisy target: the models differ, and their spread is the uncertainty
# ----------------------------------------------------------------
def test_noisy_target(tmp_path):
    noise = 0.2
    X_train, y_train, X_test, _ = make_data(noise=noise)
    exact = (2.0 * X_test["a"] * X_test["b"] + 0.5).to_numpy()

    mean_pred, sigma = sisso_ensemble(
        X_train, y_train, X_test, model_kwargs(tmp_path, n_bootstrap=6)
    )

    assert np.all(np.isfinite(mean_pred)) and np.all(np.isfinite(sigma))
    # the models trained on different bootstrap samples do not agree exactly
    assert np.all(sigma > 0)
    # but the uncertainty and the error stay of the order of the noise
    assert sigma.max() < 5 * noise
    assert np.abs(mean_pred - exact).max() < 5 * noise


# ----------------------------------------------------------------
# One SISSO run per bootstrap sample, in the folder of the iteration
# ----------------------------------------------------------------
def test_runs_are_kept_per_bootstrap_sample(tmp_path):
    X_train, y_train, X_test, _ = make_data()

    sisso_ensemble(X_train, y_train, X_test, model_kwargs(tmp_path, n_bootstrap=3, iter_no=7))

    runs = sorted(p.name for p in (tmp_path / "iter_7").iterdir())
    assert runs == ["bs_0", "bs_1", "bs_2"]
    # the models are read from these files by the Active Learning page
    for run in runs:
        assert (tmp_path / "iter_7" / run / "models" / "train_dim_1_model_0.dat").is_file()


def test_training_data_is_not_modified(tmp_path):
    X_train, y_train, X_test, _ = make_data()
    X_before, y_before, X_test_before = X_train.copy(), y_train.copy(), X_test.copy()

    sisso_ensemble(X_train, y_train, X_test, model_kwargs(tmp_path, n_bootstrap=2))

    pd.testing.assert_frame_equal(X_train, X_before)
    pd.testing.assert_series_equal(y_train, y_before)
    pd.testing.assert_frame_equal(X_test, X_test_before)
