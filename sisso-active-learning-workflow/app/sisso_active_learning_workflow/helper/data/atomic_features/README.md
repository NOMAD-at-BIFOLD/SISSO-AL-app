# Atomic features data

`no_spin_pbesol_really_tight.csv` contains atomic properties of the elements
H–No calculated with FHI-aims (PBEsol functional, spinless, `really_tight`
NAO basis set). Energies are in joule, radii in angstrom.

The file is copied unmodified from the NOMAD
[atomic-features-package](https://gitlab.mpcdf.mpg.de/nomad-lab/ai-toolkit/packages/atomic-features-package)
(`atomicfeaturespackage/data/dft/no_spin_pbesol_really_tight.csv`, commit `12792c6`),
which is distributed under the MIT License, Copyright (c) 2021 nomad-lab.
The license text is in `LICENSE.txt` in this folder.

The file is read by `helper/atomic_features.py`.
