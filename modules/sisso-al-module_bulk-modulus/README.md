# sisso-al-module_bulk-modulus

Bulk modulus of perovskites: a plugin of the
[SISSO active learning workflow](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-active-learning-workflow)
web application for the search for cubic ABO3 perovskites with a large bulk modulus.

The plugin adds the **Bulk Modulus** type of project and a demo project to the
application. The target property is `bulk_modulus_ABO3 (eV/AA^3)`.

## Installation

Install the plugin into the environment of the application:

```bash
pip install .
```

and restart the application. The plugin is discovered automatically.

## Example data

The example data of the demo project is in
`src/sisso_active_learning_workflow_modules/module_bulk_modulus/assets`: 200 calculated and 504 candidate ABO3 perovskites with the bulk modulus and features of the A and B atoms, and the template structure of a cubic perovskite.

### Origin of the data

The materials and the values of the target property are taken from the dataset of 504 cubic
ABO3 perovskites of

> L. Foppa, T. A. R. Purcell, S. V. Levchenko, M. Scheffler, and L. M. Ghiringhelli,
> *Hierarchical Symbolic Regression for Identifying Key Physical Parameters Correlated with
> Bulk Properties of Perovskites*, Phys. Rev. Lett. **129**, 055301 (2022),
> [doi:10.1103/PhysRevLett.129.055301](https://doi.org/10.1103/PhysRevLett.129.055301),

as published with the corresponding tutorial of the NOMAD AI Toolkit
(`data/hierarchical_sisso/cubic.csv` in
<https://gitlab.mpcdf.mpg.de/nomad-lab/analytics-hierarchical-sisso>): the `bulk_modulus (eV/AA^3)`
column of that file. All the 504 materials are in the candidate space; 200 of them, selected randomly among
the materials with a bulk modulus below 1.3 eV/AA^3, are used as the existing results.

According to the [terms of use of NOMAD](https://nomad-lab.eu/nomad-lab/terms.html), this
data is made available under the
[Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/)
(CC BY 4.0).

The electronegativities and the atomic stiffnesses of the A and B elements are the same as in
the tables published at <https://github.com/lfoppa/sensitivity_analysis_sisso>.

<!-- TODO: document the origin of the other feature columns (radii, orbital energies, IP, EA). -->

## Calculations with FHI-aims

With the *FHI-aims Workflow* calculation method of the application, the target property of
a new material is calculated with the equation-of-state workflow of atomate2 (`AimsEosMaker`): a full relaxation followed by fixed-cell relaxations of strained structures, with the `lightdense` species defaults and a 7x7x7 k-grid; the bulk modulus is taken from the Birch-Murnaghan fit.

The workflow is submitted to the jobflow-remote project of the application (its
`JOBFLOW_PROJECT` setting), and the resources of the jobs are taken from the configuration
of the worker. The species defaults are looked for in the folder given in the
`AIMS_SPECIES_DIR` setting of pymatgen, and FHI-aims is run with the `AIMS_CMD` setting of
atomate2.

## License

The plugin is distributed under the MIT License, see [LICENSE.txt](LICENSE.txt).

The example data is distributed under the
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license of its source, see
[Origin of the data](#origin-of-the-data). The text of the license is in
[LICENSES/CC-BY-4.0.txt](LICENSES/CC-BY-4.0.txt).
