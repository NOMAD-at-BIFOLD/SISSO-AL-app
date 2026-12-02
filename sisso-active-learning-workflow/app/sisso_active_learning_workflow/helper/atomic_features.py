# ------------------------------------------------------------
# Predefined Atomic Features (FHI-aims, PBEsol, spinless)
# ------------------------------------------------------------
#
# The data file in data/atomic_features/ is taken unmodified from the NOMAD
# atomic-features-package (MIT License, Copyright (c) 2021 nomad-lab), see
# data/atomic_features/README.md and data/atomic_features/LICENSE.txt.

from pathlib import Path

import pandas as pd

_DATA_FILE = (
    Path(__file__).parent
    / "data"
    / "atomic_features"
    / "no_spin_pbesol_really_tight.csv"
)

# The data file stores energies in joule and radii in angstrom,
# the app provides all the atomic features in atomic units.
_JOULE_PER_HARTREE = 4.35974472220717e-18
_ANGSTROM_PER_BOHR = 0.5291772109039775

# feature name: (column in the data file, unit conversion factor, description)
_FEATURES = {
    "atomic_r_s": (
        "r_s_0.0",
        _ANGSTROM_PER_BOHR,
        "Provides the s orbital atomic radii",
    ),
    "atomic_r_val": (
        "r_val_0.0",
        _ANGSTROM_PER_BOHR,
        "Provides the atomic radii of element",
    ),
    "atomic_ea": (
        "atomic_ea_by_energy_difference",
        _JOULE_PER_HARTREE,
        "Provides the atomic electron affinity calculated \nfrom energy difference",
    ),
    "atomic_ip": (
        "atomic_ip_by_energy_difference",
        _JOULE_PER_HARTREE,
        "Provides the atomic ionization potential calculated  from energy difference",
    ),
    "atomic_hfomo": (
        "atomic_hfomo",
        _JOULE_PER_HARTREE,
        "Provides the energy of highest of fully filled molecular orbital",
    ),
    "atomic_hpomo": (
        "atomic_hpomo",
        _JOULE_PER_HARTREE,
        "Provides the energy of highest partially filled molecular orbital",
    ),
    "atomic_lfumo": (
        "atomic_lfumo",
        _JOULE_PER_HARTREE,
        "Provides the energy of lowest fully filled molecular orbital",
    ),
    "atomic_lpumo": (
        "atomic_lpumo",
        _JOULE_PER_HARTREE,
        "Provides the energy lowest partially filled molecular orbital",
    ),
    "atomic_ea_by_half_charged_homo": (
        "atomic_ea_by_half_charged_homo",
        _JOULE_PER_HARTREE,
        "Provides the half charged atomic electron affinity \nof HOMO",
    ),
    "atomic_ip_by_half_charged_homo": (
        "atomic_ip_by_half_charged_homo",
        _JOULE_PER_HARTREE,
        "Provides the half charged atomic ionization potential \nof HOMO",
    ),
    "atomic_r_s_neg_1": (
        "r_s_neg_1.0",
        _ANGSTROM_PER_BOHR,
        "Provides the s orbital atomic radii of -1 charged",
    ),
    "atomic_r_val_neg_1": (
        "r_val_neg_1.0",
        _ANGSTROM_PER_BOHR,
        "Provides the atomic radii of -1 charged",
    ),
    "atomic_r_s_neg_05": (
        "r_s_neg_0.5",
        _ANGSTROM_PER_BOHR,
        "Provides the s orbital atomic radii of -0.5 charged",
    ),
    "atomic_r_val_neg_05": (
        "r_val_neg_0.5",
        _ANGSTROM_PER_BOHR,
        "Provides the atomic radii of -0.5 charged",
    ),
    "atomic_r_s_05": (
        "r_s_0.5",
        _ANGSTROM_PER_BOHR,
        "Provides the s orbital atomic radii of +0.5 charged",
    ),
    "atomic_r_val_05": (
        "r_val_0.5",
        _ANGSTROM_PER_BOHR,
        "Provides the atomic radii of +0.5 charged",
    ),
    "atomic_r_s_1": (
        "r_s_1.0",
        _ANGSTROM_PER_BOHR,
        "Provides the s orbital atomic radii of +1 charged",
    ),
    "atomic_r_val_1": (
        "r_val_1.0",
        _ANGSTROM_PER_BOHR,
        "Provides the atomic radii of +1 charged",
    ),
}

# feature name -> description, in the order shown in the Featurizing page
atomic_features_descriptions = {
    name: description for name, (_, _, description) in _FEATURES.items()
}

_df = pd.read_csv(_DATA_FILE).set_index("atomic_element_symbol")


def get_atomic_feature(atom, feature):
    """
    Get a predefined atomic feature of an element in atomic units.

    Parameters:
        atom (str): Element symbol, e.g. "Ti".
        feature (str): Feature name, one of `atomic_features_descriptions`.

    Returns:
        float: The feature value (hartree for energies, bohr for radii).
    """
    column, factor, _ = _FEATURES[feature]
    return float(_df.at[atom, column]) / factor
