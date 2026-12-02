# tests/test_atomic_features.py
import math
import pytest

from sisso_active_learning_workflow.helper.atomic_features import (
    atomic_features_descriptions,
    get_atomic_feature,
)

# ----------------------------------------------------------------
# Test the list of features offered in the Featurizing page
# ----------------------------------------------------------------
def test_features_list():
    assert len(atomic_features_descriptions) == 18
    assert list(atomic_features_descriptions)[:4] == [
        "atomic_r_s",
        "atomic_r_val",
        "atomic_ea",
        "atomic_ip",
    ]
    assert all(isinstance(d, str) and d for d in atomic_features_descriptions.values())


# ----------------------------------------------------------------
# Test the values are converted to atomic units
# ----------------------------------------------------------------
def test_values_in_atomic_units():
    # hydrogen, PBEsol: r_s = 0.55205 AA, IP = 1.9635973954390537e-18 J
    assert get_atomic_feature("H", "atomic_r_s") == pytest.approx(1.0432233, rel=1e-6)
    assert get_atomic_feature("H", "atomic_ip") == pytest.approx(0.4503927, rel=1e-6)
    assert get_atomic_feature("Ti", "atomic_r_s") == pytest.approx(2.92161107, rel=1e-8)
    assert get_atomic_feature("Ti", "atomic_ea") == pytest.approx(
        0.015298780914820308, rel=1e-12
    )


@pytest.mark.parametrize("atom", ["H", "O", "Ti", "Ba", "No"])
def test_all_features_defined(atom):
    for feature in atomic_features_descriptions:
        value = get_atomic_feature(atom, feature)
        assert isinstance(value, float)
        assert math.isfinite(value)


def test_unknown_atom_or_feature_raises():
    with pytest.raises(KeyError):
        get_atomic_feature("Xx", "atomic_r_s")
    with pytest.raises(KeyError):
        get_atomic_feature("H", "atomic_r_p")
