# Predefined atomic features

The application comes with a set of properties of the free atoms, which can be used
as primary features of the SISSO models in addition to the features provided by the user.

## Source

The data was calculated with FHI-aims with the PBEsol exchange-correlation functional,
without spin polarization, using the `really_tight` settings, for the elements from
H to No. It is taken from the NOMAD
[atomic-features-package](https://gitlab.mpcdf.mpg.de/nomad-lab/ai-toolkit/packages/atomic-features-package)
(MIT License, Copyright (c) 2021 nomad-lab).

## Units

All the features are provided in atomic units: the energies in hartree and the radii
in bohr.

## Features

| Feature                           | Description                                                        |
|-----------------------------------|--------------------------------------------------------------------|
| `atomic_r_s`                      | radius of the s orbital                                            |
| `atomic_r_val`                    | radius of the atom (of its valence orbital)                        |
| `atomic_ea`                       | electron affinity, from the difference of the total energies       |
| `atomic_ip`                       | ionization potential, from the difference of the total energies    |
| `atomic_hfomo`                    | energy of the highest fully occupied orbital                       |
| `atomic_hpomo`                    | energy of the highest partially occupied orbital                   |
| `atomic_lfumo`                    | energy of the lowest fully unoccupied orbital                      |
| `atomic_lpumo`                    | energy of the lowest partially unoccupied orbital                  |
| `atomic_ea_by_half_charged_homo`  | electron affinity, from the HOMO energy of the half charged atom   |
| `atomic_ip_by_half_charged_homo`  | ionization potential, from the HOMO energy of the half charged atom |
| `atomic_r_s_neg_1`, `atomic_r_val_neg_1`   | the radii of the atom with the charge −1                 |
| `atomic_r_s_neg_05`, `atomic_r_val_neg_05` | the radii of the atom with the charge −0.5               |
| `atomic_r_s_05`, `atomic_r_val_05`         | the radii of the atom with the charge +0.5               |
| `atomic_r_s_1`, `atomic_r_val_1`           | the radii of the atom with the charge +1                 |

## How the features are added to the materials

With a structural template
:   For each selected feature and each template atom a column `<atom>_<feature>` is added,
    with the value for the element that the material has in place of this template atom.
    For example, for the template atoms `[A]` and `[B]` the feature `atomic_ea` gives the
    columns `A_atomic_ea` and `B_atomic_ea`.

With a structural database
:   For each selected feature one column is added, with the average of the feature over
    all the atoms of the structure.
