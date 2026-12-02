# sisso-active-learning-workflow

A web application for artificial-intelligence-guided materials exploration. It combines
symbolic regression with [SISSO](https://gitlab.com/sissopp_developers/sissopp) and
first-principles calculations with [FHI-aims](https://fhi-aims.org), run with
[atomate2](https://github.com/materialsproject/atomate2), in an active learning loop.

This is the Python package of the application. The installation and usage instructions
are given in the `README.md` file in the 
[root folder](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-active-learning-workflow.git) of 
the source repository.

SISSO++ with Python bindings (`sissopp`) is required, but it is not available on PyPI and
has to be installed separately, e.g. from `conda-forge`:

```bash
conda install -c conda-forge sissopp
```
