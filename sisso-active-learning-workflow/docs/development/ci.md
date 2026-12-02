# Continuous integration

The pipeline is defined in `.gitlab-ci.yml` in the root folder of the repository.

| Job           | Image                    | What it does                                                                 |
|---------------|--------------------------|------------------------------------------------------------------------------|
| `unit-tests`  | `python` 3.11, 3.12, 3.13 | installs the application from PyPI packages only and runs all the tests; the tests that need SISSO++ are skipped |
| `end-to-end`  | `condaforge/miniforge3`  | creates a conda environment with SISSO++, runs the end-to-end tests and the unit tests |
| `packaging`   | `python:3.12`            | builds the source distribution and the wheel, checks them, installs the wheel into a clean environment and checks the installed package |
| `docs`        | `python:3.12`            | builds this documentation in the strict mode                                 |
| `pages`       | `python:3.12`            | on the default branch, builds the documentation and publishes it with GitLab Pages |

## The package check

The `packaging` job runs `ci/check_package.py` with the Python of the environment the
wheel was installed in. The script checks that

* the images, the style sheet, the data of the atomic features and the license are in the
  package;
* nothing else is: no caches, databases or tests;
* the README and the license are in the metadata;
* the application can be created and serves its pages and assets;
* the `sisso-app` command is installed and works.

To run it locally:

```bash
python -m build app
python -m venv /tmp/venv
/tmp/venv/bin/pip install app/dist/*.whl
cd /tmp && /tmp/venv/bin/python /path/to/repository/ci/check_package.py
```

It has to be run from a directory other than the repository, so that the installed
package is used and not the sources.

## Running a job locally

The scripts of the jobs can be run in the same Docker images, for example for the unit
tests:

```bash
docker run --rm -v "$PWD":/src:ro python:3.12 bash -c \
    'cp -r /src /build && cd /build && pip install "./app[tests]" && pytest tests -rs'
```
