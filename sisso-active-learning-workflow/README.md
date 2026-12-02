# sisso-active-learning-workflow

A web application for artificial-intelligence-guided materials exploration. It combines
symbolic regression with [SISSO](https://gitlab.com/sissopp_developers/sissopp) and
first-principles calculations with [FHI-aims](https://fhi-aims.org) in an active learning
loop: a SISSO model is trained on the materials calculated so far, the model and its
uncertainty are used to pick the most promising candidate, the target property of this
candidate is calculated, and the model is trained again.

The application guides the user through the whole workflow in the browser: uploading the
data, selecting the features, training the model, the active learning with precalculated
data or with FHI-aims workflows run with [atomate2](https://github.com/materialsproject/atomate2),
and downloading the results. The target properties (e.g. the bulk modulus of perovskites)
are provided by plugins, so that new use cases can be added without changing the
application itself.

## Documentation

The documentation is in the [`docs`](docs/index.md) folder and is published with 
[GitLab Pages](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/):

* [Installation](docs/installation/prerequisites.md) and
  [configuration](docs/installation/configuration.md);
* [Usage](docs/usage/walkthrough.md), with a walkthrough of all the pages;
* [Creating your plugin](docs/plugins/concepts.md);
* [Deployment and security](docs/deployment.md);
* [Testing](docs/development/testing.md) and the rest of the development documentation.

## Quick start

SISSO++ is not available on PyPI, so create a conda environment with it first. A running
[MongoDB](https://www.mongodb.com/docs/manual/installation/) server and
a [jobflow-remote](docs/installation/jobflow-remote.md) project are also needed.

```bash
conda create -n sisso-app -c conda-forge python=3.12 sissopp
conda activate sisso-app

git clone https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-active-learning-workflow.git
cd sisso-active-learning-workflow
pip install ./app
```

The application then needs at least one _plugin_ to be installed. There are 4 plugins available in
[SISSO Web App](https://gitlab.com/FHI-aims-club/sisso-web-app) project:

 - [Cohesive energy for single perovskites](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_cohesive-energy.git)
 - [Bulk modulus for single perovskites](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_bulk-modulus.git)
 - [Bulk modulus for double perovskites](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_bulk-modulus-double-perovskites.git)
 - [Pourbaix energy for acid-stable oxides](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_pourbaix-energy.git)

Install one or several of those, for example

```bash
pip install git+https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_bulk-modulus.git
```

or [write your own](docs/plugins/concepts.md). Then start the application:

```bash
sisso-app
```

The application is then available at <http://127.0.0.1:8054/dash/>.

The application has no user management: it is meant for a single user or a group of users
who trust each other, see [Deployment and security](docs/deployment.md).

## Tests

```bash
pip install "./app[tests]"
pytest tests
```

## Citing

If you use this application, please cite it with the metadata in
[CITATION.cff](CITATION.cff), together with the SISSO method and its SISSO++ implementation:

* R. Ouyang, S. Curtarolo, E. Ahmetcik, M. Scheffler, and L. M. Ghiringhelli,
  *SISSO: A compressed-sensing method for identifying the best low-dimensional descriptor
  in an immensity of offered candidates*, Phys. Rev. Materials **2**, 083802 (2018).
* T. A. R. Purcell, M. Scheffler, C. Carbogno, and L. M. Ghiringhelli,
  *SISSO++: A C++ Implementation of the Sure-Independence Screening and Sparsifying
  Operator Approach*, J. Open Source Softw. **7**, 3960 (2022).

## Changelog

The changes between the versions are listed in [CHANGELOG.md](CHANGELOG.md).

## License

The application is distributed under the MIT License, see [LICENSE.txt](LICENSE.txt).

The predefined atomic features are taken from the NOMAD
[atomic-features-package](https://gitlab.mpcdf.mpg.de/nomad-lab/ai-toolkit/packages/atomic-features-package),
which is distributed under the MIT License as well (see
`app/sisso_active_learning_workflow/helper/data/atomic_features`).

Two of the images of the home page are adapted from a figure of A. S. Nair, L. Foppa, and
M. Scheffler, [arXiv:2412.05947](https://arxiv.org/abs/2412.05947), and are distributed
under the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license, see
[ATTRIBUTION.md](app/sisso_active_learning_workflow/assets/ATTRIBUTION.md).
