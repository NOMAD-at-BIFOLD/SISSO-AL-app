"""
helper.py

This module implements SISSO-based ensemble modeling and active learning logic
for materials property prediction.

Key Components:
---------------
1. sisso_ensemble:
   - Trains multiple SISSORegressor models using bootstrap sampling.
   - Returns mean predictions and uncertainty estimates.

2. AcquisitionFunction:
   - Implements standard acquisition functions (EI, PI, UCB, etc.)
   - Used to guide active learning selection.
"""

import os
import warnings

warnings.filterwarnings("ignore")
from typing import List

import numpy as np
import pandas as pd
from scipy.stats import norm

from sisso_active_learning_workflow.helper.sisso import SISSORegressor

# The background steps of the app run in processes forked from the server, which
# inherit the state of the random generator of numpy: without a new seed, every
# step would draw the same "random" candidate and the same bootstrap samples.
if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=np.random.seed)

# ------------------------------------
# SISSO ensemble training and uncertainty estimation
# ------------------------------------


def sisso_ensemble(
    X_train: pd.DataFrame,
    y_train: pd.DataFrame,
    X_test: pd.DataFrame,
    model_kwargs: list,
):
    """
    Run SISSO multiple times with bootstrapping to estimate prediction uncertainty.

    Parameters:
        X_train, y_train: training features and labels
        X_test: test features
        model_kwargs: config dict for SISSO (e.g. opset, desc_dim, etc.)

    Returns:
        mean_pred: averaged predictions over bootstrap
        sigma: standard deviation (uncertainty) over predictions
    """
    sisso_est = SISSORegressor(
        allowed_ops=model_kwargs["opset"],
        n_dim=model_kwargs["desc_dim"],
        max_rung=model_kwargs["max_rung"],
        n_sis_select=model_kwargs["n_sis_select"],
        n_residual=model_kwargs["n_residual"],
    )
    n_samples = X_train.shape[0]
    bs_preds = {}
    n_bootstrap = model_kwargs["n_bootstrap"]
    for i in range(n_bootstrap):
        print(f"bootstrap loops: {i}/{n_bootstrap}")
        bootstrap_indices = np.random.choice(n_samples, n_samples, replace=True)
        X_bootstrap = X_train.iloc[bootstrap_indices, :]
        if isinstance(y_train, pd.DataFrame):
            y_bootstrap = y_train.iloc[bootstrap_indices, :]
        else:
            y_bootstrap = y_train[bootstrap_indices]

        sisso_est.workdir = (
            f"{model_kwargs['workdir']}/iter_{model_kwargs['iter_no']}/bs_{i}"
        )
        sisso_est.fit(X_bootstrap, y_bootstrap)
        pred = sisso_est.predict(X_test)
        bs_preds[f"bs_{i}"] = pred
    array_data = np.array(list(bs_preds.values()))
    mean_pred = np.mean(array_data, axis=0)
    sigma = np.std(array_data, axis=0)
    return mean_pred, sigma


# ------------------------------------
# Exclusion of the candidates with too uncertain predictions
# ------------------------------------

# Default limit of the uncertainty of a prediction, in the standard deviations
# of the target property of the calculated materials
MAX_UNCERTAINTY_FACTOR = 5.0


def get_max_uncertainty(y_train, max_uncertainty=None):
    """
    Get the largest uncertainty of a prediction for a candidate to be considered.

    Parameters:
        y_train: target property of the calculated materials
        max_uncertainty: the limit in the units of the target property; if None,
            MAX_UNCERTAINTY_FACTOR standard deviations of y_train are used, so that
            the limit follows the units and the scale of the target property

    Returns:
        the limit in the units of the target property (infinity for no limit)
    """
    if max_uncertainty is not None:
        return float(max_uncertainty)
    spread = float(np.std(np.asarray(y_train, dtype=float)))
    if not np.isfinite(spread) or spread == 0.0:
        return np.inf
    return MAX_UNCERTAINTY_FACTOR * spread


def exclude_uncertain_candidates(scores, unct, max_uncertainty):
    """
    Exclude the candidates whose predictions are too uncertain from the acquisition.

    A very large spread of the predictions of the ensemble shows that the models
    are extrapolating for this candidate, and its score is meaningless.

    Parameters:
        scores: acquisition scores of the candidates
        unct: uncertainties of the predictions
        max_uncertainty: the largest uncertainty for a candidate to be considered

    Returns:
        the scores with NaN for the excluded candidates

    Raises:
        ValueError: if all the candidates are excluded
    """
    scores = np.where(np.asarray(unct) > max_uncertainty, np.nan, np.asarray(scores, dtype=float))
    if np.all(np.isnan(scores)):
        raise ValueError(
            "The predictions for all the candidate materials are too uncertain "
            f"(the uncertainty is above {max_uncertainty:.3g}) to select the next one. "
            "Use the Random acquisition strategy, or train the model with other features."
        )
    return scores


# ------------------------------------
# Acquisition Function for Active Learning
# ------------------------------------


class AcquisitionFunction:
    """
    Analytical acquisition functions for Active Learning, the traditional ones are included, one may choose to define alternative ones based on the specific use case,
    some useful information can be found at https://anhosu.com/post/acquisition-functions-r/

    Arguments:
        mean_pred: np.ndarray of predicted means
        unct: np.ndarray of uncertainty estimates
        current_best: current best observed value
        maximize: whether we are maximizing (True) or minimizing (False)
    """

    def __init__(
        self,
        mean_pred: np.ndarray,
        unct: np.ndarray,
        current_best: float,
        maximize: bool = False,
    ):
        self.mean_pred = mean_pred
        self.unct = unct
        self.current_best = current_best
        self.maximize = maximize

    # Probability of Improvement (PI)
    def PI(self, epsilon: float = 0.0) -> np.ndarray:
        sigma = np.maximum(self.unct, 1e-9)
        if self.maximize:
            z = (self.mean_pred - self.current_best - epsilon) / sigma
        else:
            z = (self.current_best - self.mean_pred - epsilon) / sigma
        return norm.cdf(z)

    # Expected Improvement (EI)
    def EI(self, epsilon: float = 0.01) -> np.ndarray:
        sigma = np.maximum(self.unct, 1e-9)
        if self.maximize:
            improvement = self.mean_pred - self.current_best - epsilon
            z = improvement / sigma
        else:
            improvement = self.current_best - self.mean_pred - epsilon
            z = improvement / sigma
        ei = improvement * norm.cdf(z) + sigma * norm.pdf(z)
        ei[sigma <= 0] = 0.0
        return ei

    # Upper Confidence Bound (UCB)
    def UCB(self, epsilon: float = 0.5) -> np.ndarray:
        return self.mean_pred + epsilon * self.unct

    # Lower Confidence Bound (LCB)
    def LCB(self, epsilon: float = 0.5) -> np.ndarray:
        return self.mean_pred - epsilon * self.unct

    # Maximum Likelihood of Improvement (MLI), useful when a optimization towards a target window is preferred
    def MLI(self, target_window: List[float]) -> np.ndarray:
        x1, x2 = target_window
        sigma = np.maximum(self.unct, 1e-9)
        norm_dist = norm(loc=self.mean_pred, scale=sigma)
        return norm_dist.cdf(x2) - norm_dist.cdf(x1)
