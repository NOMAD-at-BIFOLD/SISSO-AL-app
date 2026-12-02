# SISSO-AL-app

A web application for artificial-intelligence-guided materials exploration. It combines
symbolic regression with [SISSO](https://gitlab.com/sissopp_developers/sissopp) and
first-principles calculations with [FHI-aims](https://fhi-aims.org) in an active learning
loop: a SISSO model is trained on the materials calculated so far, the model and its
uncertainty are used to pick the most promising candidate, the target property of this
candidate is calculated, and the model is trained again.

The application guides the user through the whole workflow in the browser: uploading the
data, selecting the features, training the model, the active learning with precalculated
data or with FHI-aims workflows run with [atomate2](https://github.com/materialsproject/atomate2),
and downloading the results.

The code has two parts:

* the **workflow**: the application itself with its tests and documentation, in
  [`sisso-active-learning-workflow/`](sisso-active-learning-workflow/);
* the **modules**: material property computation plugins, in [`modules/`](modules/).

Current modules:

* [bulk modulus](modules/sisso-al-module_bulk-modulus/), demo with ABO3 perovskites, or with
  [A2BB'O6 double perovskites](modules/sisso-al-module_bulk-modulus-double-perovskites/);
* [cohesive energy](modules/sisso-al-module_cohesive-energy/), demo with ABO3 perovskites;
* [Pourbaix free energy](modules/sisso-al-module_pourbaix-energy/), demo with acid-stable oxides.

A hands-on [tutorial](https://nomad-at-bifold.github.io/SISSO-AL-app/tutorial/) walks you through a demo project. You can
also [create your own plugin](https://nomad-at-bifold.github.io/SISSO-AL-app/plugins/concepts/) for
any material property of interest; see [CONTRIBUTING.md](CONTRIBUTING.md).

## Documentation

The documentation is published at <https://nomad-at-bifold.github.io/SISSO-AL-app/>, and the tutorial at
<https://nomad-at-bifold.github.io/SISSO-AL-app/tutorial/>:

* [Installation](https://nomad-at-bifold.github.io/SISSO-AL-app/installation/prerequisites/) and
  [configuration](https://nomad-at-bifold.github.io/SISSO-AL-app/installation/configuration/);
* [Usage](https://nomad-at-bifold.github.io/SISSO-AL-app/usage/walkthrough/), with a walkthrough of all the pages;
* [Creating your plugin](https://nomad-at-bifold.github.io/SISSO-AL-app/plugins/concepts/);
* [Deployment and security](https://nomad-at-bifold.github.io/SISSO-AL-app/deployment/);
* [Testing](https://nomad-at-bifold.github.io/SISSO-AL-app/development/testing/) and the rest of the
  development documentation;
* [Tutorial](https://nomad-at-bifold.github.io/SISSO-AL-app/tutorial/).

Both are MkDocs sites, with their sources in [`sisso-active-learning-workflow/docs/`](sisso-active-learning-workflow/docs/) and
[`tutorial/Tutorial/`](tutorial/Tutorial/). To preview them locally:
`mkdocs serve -f sisso-active-learning-workflow/mkdocs.yml` and `mkdocs serve -f tutorial/mkdocs.yml`.

## Quick start

SISSO++ is not available on PyPI, so create a conda environment with it first. A running
[MongoDB](https://www.mongodb.com/docs/manual/installation/) server and a
[jobflow-remote](sisso-active-learning-workflow/docs/installation/jobflow-remote.md) project
are also needed.

```bash
conda create -n sisso-app -c conda-forge python=3.12 sissopp
conda activate sisso-app

pip install ./sisso-active-learning-workflow/app
pip install ./modules/sisso-al-module_bulk-modulus    # one or several plugins
sisso-app
```

The application is then available at <http://127.0.0.1:8054/dash/>.

## Tests

```bash
pip install "./sisso-active-learning-workflow/app[tests]"
cd sisso-active-learning-workflow && pytest tests
```

## Citing

If you use this application, please cite it with the metadata in
[CITATION.cff](sisso-active-learning-workflow/CITATION.cff), together with the SISSO method
and its SISSO++ implementation:

* R. Ouyang, S. Curtarolo, E. Ahmetcik, M. Scheffler, and L. M. Ghiringhelli,
  Phys. Rev. Materials **2**, 083802 (2018).
* T. A. R. Purcell, M. Scheffler, C. Carbogno, and L. M. Ghiringhelli,
  J. Open Source Softw. **7**, 3960 (2022).

## License

The code is distributed under the MIT License, see [LICENSE.txt](LICENSE.txt). The example
data of the plugins and two images of the home page are distributed under CC BY 4.0; the
copyright and licence of every file are given in [REUSE.toml](REUSE.toml). To contribute,
see [CONTRIBUTING.md](CONTRIBUTING.md).

## Acknowledgements

This project builds on the SISSO Active Learning Workflow, its plugins and its tutorial,
developed by [Molecular Simulations from First Principles e.V.](https://gitlab.com/FHI-aims-club)
(MS1P) and released under the MIT License. The application was originally designed and
created by Yi Yao, and was developed by Yi Yao, Konstantin Lion and Andrei Sobolev; the
tutorial was written by Andrei Sobolev. We thank MS1P and the authors for making their work
available. Reference to original code base:

* [sisso-active-learning-workflow](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-active-learning-workflow) (`0e92b45`);
* [sisso-al-module_bulk-modulus](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_bulk-modulus) (`18391ff`),
  […_bulk-modulus-double-perovskites](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_bulk-modulus-double-perovskites) (`91c6b2c`),
  […_cohesive-energy](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_cohesive-energy) (`6f392d6`),
  […_pourbaix-energy](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_pourbaix-energy) (`102ea30`);
* [sisso-webapp-tutorial](https://gitlab.com/FHI-aims-club/tutorials/sisso-webapp-tutorial) (`c91b861`).
