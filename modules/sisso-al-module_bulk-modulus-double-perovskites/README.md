# sisso-al-module_bulk-modulus-double-perovskites

Bulk modulus of double perovskites: a plugin of the
[SISSO active learning workflow](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-active-learning-workflow)
web application for the search for A2BB'O6 double perovskites with a large bulk modulus.

The plugin adds the **Bulk Modulus Double Perovskites** type of project and a demo project to the
application. The target property is `bulk_modulus_A2B1B2O6 (eV/AA^3)`.

## Installation

Install the plugin into the environment of the application:

```bash
pip install .
```

and restart the application. The plugin is discovered automatically.

## Example data

The example data of the demo project is in
`src/sisso_active_learning_workflow_modules/module_bulk_modulus_double_perovskites/assets`: 
311 calculated and 4583 candidate A2B1B2O6 double perovskites with the bulk modulus, 
the lattice constant and features of the atoms, and the template structure of a double perovskite.

### Origin of the data

The 4,583 cubic A2BB'O6 perovskites and their lattice constants are the dataset of

> L. Foppa and M. Scheffler, *How SISSO-derived materials genes shape materials properties:
> An analytical sensitivity analysis*, Phys. Rev. Materials **10**, 093601 (2026),
> [doi:10.1103/gk23-cfh1](https://doi.org/10.1103/gk23-cfh1),

published at <https://github.com/lfoppa/sensitivity_analysis_sisso>
(`data/perovskite_properties.csv`). As described in the Supplemental Material of the paper,
the data was created with density-functional theory calculations with the PBEsol
exchange-correlation functional as implemented in FHI-aims. The double perovskites are
modelled in the rock-salt-like (ordered) structure, as 2x2x2 supercells (40 atoms) of the unit
cell of the single perovskites ABO3, and the lattice constant is half of the size of the
unit cell of the model.

The bulk moduli were provided by Yi Yao together with the lattice constants. They are not
a part of the publication above, and are published here for the first time.

The publication is distributed under the
[Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/)
(CC BY 4.0); the bulk moduli are made available here under the same license.

The electronegativities of the elements are the same as in the table published in the
repository above.

<!-- TODO: confirm the statement about the bulk moduli, and document the origin of the other feature columns (radii, orbital energies, IP, EA). -->

## Calculations with FHI-aims

With the *FHI-aims Workflow* calculation method of the application, the target property of
a new material is calculated with the equation-of-state workflow of atomate2 (`AimsEosMaker`): 
a full relaxation followed by fixed-cell relaxations of strained structures, with the `lightdense` 
species defaults and a 7x7x7 k-grid; the bulk modulus is taken from the Birch-Murnaghan fit.

The workflow is submitted to the jobflow-remote project of the application (its
`JOBFLOW_PROJECT` setting), and the resources of the jobs are taken from the configuration
of the worker. The species defaults are looked for in the folder given in the
`AIMS_SPECIES_DIR` setting of pymatgen, and FHI-aims is run with the `AIMS_CMD` setting of
atomate2.

## License

The plugin is distributed under the MIT License, see [LICENSE.txt](LICENSE.txt).

The example data is distributed under the
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license, see
[Origin of the data](#origin-of-the-data). The text of the license is in
[LICENSES/CC-BY-4.0.txt](LICENSES/CC-BY-4.0.txt).
