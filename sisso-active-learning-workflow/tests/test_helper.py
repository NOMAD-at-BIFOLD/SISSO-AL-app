# tests/test_acquisition.py
import os

import numpy as np
import pytest
from scipy.stats import norm

# replace this with the real import path
from sisso_active_learning_workflow.helper.helper import (
    MAX_UNCERTAINTY_FACTOR,
    AcquisitionFunction,
    exclude_uncertain_candidates,
    get_max_uncertainty,
)

def test_PI_basic():
    # mean_pred = [0, 1], unct = [1, 1], current_best = 1
    af = AcquisitionFunction(
        mean_pred=np.array([0.0, 1.0]), 
        unct=np.array([1.0, 1.0]), 
        current_best=1.0
    )
    # default epsilon = 0: (1 - mean_pred)/unct => [1, 0]
    pi = af.PI()
    expected = norm.cdf(np.array([1.0, 0.0]))
    assert np.allclose(pi, expected, atol=1e-7)
    # (1 - mean_pred - epsilon)/unct => [0.5, -0.5]
    pi = af.PI(epsilon=0.5)
    expected = norm.cdf(np.array([0.5, -0.5]))
    assert np.allclose(pi, expected, atol=1e-7)

def test_EI_basic():
    mean = np.array([0.0, 1.0, 2.0])
    unct = np.array([1.0, 0.5, 2.0])
    af = AcquisitionFunction(mean_pred=mean, unct=unct, current_best=1.0)

    ei = af.EI(epsilon=0.1)
    # Manual expected: (best - μ - ε) Φ(z) + σ φ(z), z = (best - μ - ε)/σ
    improvement = 1.0 - mean - 0.1
    z = improvement / unct
    expected = improvement * norm.cdf(z) + unct * norm.pdf(z)
    assert np.allclose(ei, expected, atol=1e-8)
    assert np.all(ei >= 0)


def test_PI_and_EI_maximize():
    mean = np.array([0.0, 1.0, 2.0])
    unct = np.array([1.0, 0.5, 2.0])
    af = AcquisitionFunction(
        mean_pred=mean, unct=unct, current_best=1.0, maximize=True
    )

    # improvement is now measured above the current best: (μ - best - ε)
    improvement = mean - 1.0 - 0.1
    z = improvement / unct
    assert np.allclose(af.PI(epsilon=0.1), norm.cdf(z), atol=1e-8)
    expected = improvement * norm.cdf(z) + unct * norm.pdf(z)
    assert np.allclose(af.EI(epsilon=0.1), expected, atol=1e-8)

    # the largest prediction is the most promising one, opposite to minimizing
    af_min = AcquisitionFunction(mean_pred=mean, unct=unct, current_best=1.0)
    same_unct = np.ones(3)
    af.unct = af_min.unct = same_unct
    assert np.argmax(af.PI()) == 2
    assert np.argmax(af_min.PI()) == 0


@pytest.mark.parametrize("epsilon", [0.0, 2.5, 10.0])
def test_LCB_and_UCB(epsilon):
    mean = np.array([1.0, 3.0, -1.0])
    unct = np.array([0.5, 2.0, 1.0])
    af = AcquisitionFunction(mean_pred=mean, unct=unct, current_best=0.0)

    lcb = af.LCB(epsilon=epsilon)
    ucb = af.UCB(epsilon=epsilon)
    assert np.allclose(lcb, mean - epsilon * unct)
    assert np.allclose(ucb, mean + epsilon * unct)


def test_MLI_basic():
    # one‐dimensional example
    mean = np.array([0.0, 1.0])
    unct = np.array([1.0, 2.0])
    af = AcquisitionFunction(mean_pred=mean, unct=unct, current_best=0.0)

    # target window [a, b] = [-1, 1]
    out = af.MLI(target_window=[-1.0, 1.0])

    # Manual expected: Φ((1 - μ)/σ) - Φ((-1 - μ)/σ)
    expected = norm(loc=mean, scale=unct).cdf(1.0) - norm(loc=mean, scale=unct).cdf(-1.0)
    assert np.allclose(out, expected, atol=1e-8)


# ----------------------------------------------------------------
# Zero uncertainty: all the models of the ensemble agree
# ----------------------------------------------------------------
@pytest.mark.parametrize("maximize", [False, True])
def test_PI_and_EI_zero_uncertainty(maximize):
    # predictions better than, equal to and worse than the current best
    improvement = np.array([0.5, 0.0, -0.5])
    mean = 1.0 + improvement if maximize else 1.0 - improvement
    af = AcquisitionFunction(
        mean_pred=mean, unct=np.zeros(3), current_best=1.0, maximize=maximize
    )

    pi = af.PI(epsilon=0.0)
    ei = af.EI(epsilon=0.0)
    assert np.all(np.isfinite(pi)) and np.all(np.isfinite(ei))
    # a certain improvement, a tie, and certainly no improvement
    assert np.allclose(pi, [1.0, 0.5, 0.0])
    # the expected improvement is the improvement itself, if there is any
    assert np.allclose(ei, [0.5, 0.0, 0.0], atol=1e-8)
    assert np.argmax(pi) == 0 and np.argmax(ei) == 0


def test_PI_and_EI_mixed_uncertainty():
    # only some of the predictions have zero uncertainty
    mean = np.array([0.0, 0.0])
    unct = np.array([0.0, 1.0])
    af = AcquisitionFunction(mean_pred=mean, unct=unct, current_best=1.0)

    assert np.allclose(af.PI(), [1.0, norm.cdf(1.0)])
    expected_ei = 1.0 * norm.cdf(1.0) + 1.0 * norm.pdf(1.0)
    assert np.allclose(af.EI(epsilon=0.0), [1.0, expected_ei])


def test_UCB_and_LCB_zero_uncertainty():
    mean = np.array([1.0, 3.0, -1.0])
    af = AcquisitionFunction(mean_pred=mean, unct=np.zeros(3), current_best=0.0)
    assert np.allclose(af.UCB(epsilon=2.0), mean)
    assert np.allclose(af.LCB(epsilon=2.0), mean)


def test_MLI_zero_uncertainty():
    # predictions below, inside and above the target window [-1, 1]
    mean = np.array([-2.0, 0.0, 2.0])
    af = AcquisitionFunction(mean_pred=mean, unct=np.zeros(3), current_best=0.0)

    out = af.MLI(target_window=[-1.0, 1.0])

    assert np.all(np.isfinite(out))
    assert np.allclose(out, [0.0, 1.0, 0.0])


def test_MLI_mixed_uncertainty():
    mean = np.array([0.0, 0.0])
    unct = np.array([0.0, 2.0])
    af = AcquisitionFunction(mean_pred=mean, unct=unct, current_best=0.0)

    out = af.MLI(target_window=[-1.0, 1.0])

    expected = norm(loc=0.0, scale=2.0).cdf(1.0) - norm(loc=0.0, scale=2.0).cdf(-1.0)
    assert np.allclose(out, [1.0, expected])


# ----------------------------------------------------------------
# Exclusion of the candidates with too uncertain predictions
# ----------------------------------------------------------------
@pytest.mark.parametrize("scale", [1.0e-3, 1.0, 1.0e3])
def test_max_uncertainty_follows_the_scale_of_the_target(scale):
    y_train = scale * np.array([1.0, 2.0, 3.0, 4.0])
    expected = MAX_UNCERTAINTY_FACTOR * np.std(y_train)

    assert get_max_uncertainty(y_train) == pytest.approx(expected)
    # the same data in other units gives the same selection of the candidates
    scores = np.array([0.1, 0.9, 0.5])
    unct = scale * np.array([0.5, 10.0, 2.0])
    selected = exclude_uncertain_candidates(scores, unct, get_max_uncertainty(y_train))
    assert np.isnan(selected[1]) and np.nanargmax(selected) == 2


def test_max_uncertainty_given_explicitly():
    assert get_max_uncertainty(np.array([1.0, 2.0, 3.0]), max_uncertainty=0.25) == 0.25
    assert get_max_uncertainty([1.0, 2.0], max_uncertainty=2) == 2.0


def test_max_uncertainty_without_a_spread():
    # no limit if the spread of the target property is not defined
    assert get_max_uncertainty(np.array([2.0, 2.0, 2.0])) == np.inf
    assert get_max_uncertainty(np.array([2.0])) == np.inf


def test_exclude_uncertain_candidates():
    scores = np.array([3.0, 2.0, 1.0])
    unct = np.array([10.0, 0.5, 1.0])

    out = exclude_uncertain_candidates(scores, unct, max_uncertainty=1.0)

    # only the candidates above the limit are excluded
    assert np.isnan(out[0]) and out[1] == 2.0 and out[2] == 1.0
    assert np.nanargmax(out) == 1
    # the scores given by the acquisition function are not modified
    assert scores[0] == 3.0
    # no limit
    assert np.array_equal(exclude_uncertain_candidates(scores, unct, np.inf), scores)


def test_all_candidates_excluded():
    with pytest.raises(ValueError, match="too uncertain"):
        exclude_uncertain_candidates(np.array([1.0, 2.0]), np.array([5.0, 6.0]), 1.0)


def test_random_numbers_differ_between_forked_processes():
    # the background steps of the app run in processes forked from the server
    def draw_in_child():
        read, write = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.write(write, str(np.random.randint(10**9)).encode())
            os._exit(0)
        os.waitpid(pid, 0)
        os.close(write)
        with os.fdopen(read) as pipe:
            return int(pipe.read())

    np.random.seed(0)
    assert len({draw_in_child() for _ in range(4)}) > 1

