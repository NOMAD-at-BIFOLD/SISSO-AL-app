# sisso-al-module_pourbaix-energy

Pourbaix free energy of oxides: a plugin of the
[SISSO active learning workflow](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-active-learning-workflow)
web application for the search for oxides that are stable in acid, i.e. with a low Pourbaix free energy.

The plugin adds the **Pourbaix Free Energy** type of project and a demo project to the
application. The target property is `g_pbx (eV/atom)`.

## Installation

Install the plugin into the environment of the application:

```bash
pip install .
```

and restart the application. The plugin is discovered automatically.

## Example data

The example data of the demo project is in
`src/sisso_active_learning_workflow_modules/module_pourbaix_energy/assets`: 130 calculated and 3291 candidate oxides with the Pourbaix free energy and features of the materials, and an ASE database with the structures and the energies of 7026 materials, which also contains the competing phases.

### Origin of the data

The structural database is the PBEsol database (7,026 materials) of

> A. S. Nair, L. Foppa, and M. Scheffler, *Materials Database from All-electron Hybrid
> Functional DFT Calculations*, [arXiv:2504.20812](https://arxiv.org/abs/2504.20812) (2025),

published at figshare,
[doi:10.6084/m9.figshare.28375538](https://doi.org/10.6084/m9.figshare.28375538) (`pbesol.db`),
under the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/):
the structures were relaxed with the PBEsol functional with FHI-aims, and the energies are
the PBEsol total energies.

The Pourbaix free energies in the spreadsheets were calculated with the code of this plugin,
which uses the Pourbaix module of the [Atomic Simulation Environment](https://wiki.fysik.dtu.dk/ase/)
(`ase.pourbaix`), from the energies in this database, at U = 1.23 V and pH = 0. They are therefore PBEsol values,
and differ from the HSE06 values published in

> A. S. Nair, L. Foppa, and M. Scheffler, *Materials-Discovery Workflows Guided by Symbolic
> Regression: Identifying Acid-Stable Oxides for Electrocatalysis*,
> [arXiv:2412.05947](https://arxiv.org/abs/2412.05947) (2024),

which describes the approach.

<!-- TODO: document the origin of the feature columns of the spreadsheets. -->

## Calculations with FHI-aims

With the *FHI-aims Workflow* calculation method of the application, the target property of
a new material is calculated with static calculations with atomate2 (`StaticMaker`, the `lightdense` species defaults, a 2x2x2 k-grid) of the phases of the chemical system of the material whose energies are not yet in the structural database; the Pourbaix free energy at U = 1.23 V and pH = 0 is then evaluated from the database.

The workflow is submitted to the jobflow-remote project of the application (its
`JOBFLOW_PROJECT` setting), and the resources of the jobs are taken from the configuration
of the worker. The species defaults are looked for in the folder given in the
`AIMS_SPECIES_DIR` setting of pymatgen, and FHI-aims is run with the `AIMS_CMD` setting of
atomate2.

## License

The plugin is distributed under the MIT License, see [LICENSE.txt](LICENSE.txt).

The structural database in the example data is distributed under the
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license of its source, see
[Origin of the data](#origin-of-the-data). The text of the license is in
[LICENSES/CC-BY-4.0.txt](LICENSES/CC-BY-4.0.txt).
