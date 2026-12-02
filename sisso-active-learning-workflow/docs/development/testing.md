# Testing

## Running the tests

Install the application with the `tests` extra and run [pytest](https://pytest.org) in
the root folder of the repository:

```bash
pip install -e "./app[tests]"
pytest tests
```

The tests need neither a running MongoDB server, nor a jobflow-remote project, nor
FHI-aims. Without `sissopp` the tests that need it are skipped; `pytest -rs` lists the
skipped tests with the reasons.

## Unit tests

| File                               | What is tested                                                         |
|------------------------------------|------------------------------------------------------------------------|
| `test_app.py`                      | the creation of the application, the navigation, the command line      |
| `test_home.py`                     | the home page                                                          |
| `test_helper.py`                   | the acquisition functions                                              |
| `test_sisso_ensemble.py`           | the ensemble of SISSO models and its uncertainties (needs `sissopp`)   |
| `test_atomic_features.py`          | the predefined atomic features and their units                         |
| `test_helper_mongodb.py`           | saving and loading the data of the projects, the archives for download |
| `test_helper_workflow_state.py`    | the recovery of the state of a project after a failed step             |
| `test_helper_sessions.py`          | the validation of the project names in the paths and in the database queries |
| `test_helper_jobflow.py`           | the selection of the jobflow-remote project, fetching the FHI-aims outputs |
| `test_helper_sisso_subpackages.py` | the discovery of the plugins                                           |
| `test_sisso_subpackages.py`        | the base class of the plugins, saving the uploaded files               |
| `test_plugin_contract.py`          | the contract between the application and the plugins, for every installed plugin |
| `test_settings.py`                 | the settings file and the environment variables                        |
| `test_sisso.py`                    | the behaviour with and without `sissopp`                               |

The database is replaced by an in-memory one ([mongomock](https://github.com/mongomock/mongomock))
and jobflow-remote by fakes in these tests.

## End-to-end tests

`tests/e2e/test_workflow.py` runs the whole workflow: it calls the callbacks of the pages
in the order a user triggers them.

* `test_demo_project` loads a demo project and checks that the example data is uploaded.
* `test_failed_steps_do_not_block_the_project` makes the model training and an iteration
  of the active learning fail, and checks that the error is shown and the step can be
  repeated.
* `test_new_project_workflow` creates a project, uploads the two spreadsheets and the
  structural template, selects the features, trains a SISSO model, runs the active
  learning with every acquisition strategy, downloads the archives and loads the project
  again.

The tests use

* the plugin in `tests/e2e/plugins`, with a small synthetic example dataset for which the
  SISSO model is exact;
* an in-memory database, [mongomock](https://github.com/mongomock/mongomock);
* SISSO++ – the tests are skipped if `sissopp` is not installed.

`tests/conftest.py` adds the plugin of the tests to the Python path before the application
is imported, because the plugins are discovered at the import.

## What is not covered

* The calculation of the target property with FHI-aims: the tests use the **Copy**
  calculation method only.
* The pages in a browser: the tests call the callbacks directly and do not check the
  rendering or the JavaScript side of Dash.
* A deployment with a production WSGI server and Celery.

## The `sissopp` exit code workaround

In a shell with the Intel oneAPI environment loaded, the Python interpreter aborts at
exit after `sissopp` was imported, even if all the tests have passed, see the
[prerequisites](../installation/prerequisites.md#sisso). `tests/conftest.py` contains
a workaround, so that the result of the tests does not depend on the shell they are run
from: if `sissopp` was imported, the test session is left with the exit status of pytest
before the interpreter shuts down.
