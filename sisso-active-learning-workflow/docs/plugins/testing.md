# Testing a plugin

## The plugin of the tests of the application

The repository of the application contains a small plugin, which is used by its
end-to-end tests:

```text
tests/e2e/plugins/sisso_active_learning_workflow_modules/module_e2e_test/information.py
```

It comes with a small synthetic example dataset and does not implement the FHI-aims
workflow. It is the minimal example of a working plugin.

## Checking that the plugin is loaded

After the plugin is installed, it has to be found by the application:

```bash
python -c "
from sisso_active_learning_workflow.helper.helper_sisso_subpackages import (
    get_subpackage_information, list_subpackages)
print(list_subpackages)
print(get_subpackage_information('module_my_property').name)
"
```

An error in `information.py`, e.g. a missing field of `SISSOSubPackage` or a failed import,
is reported here with the full traceback.

## Checking the plugin against the contract

The tests of the application contain the checks of everything the application relies on
in a plugin. They are run for every plugin installed in the environment, so to check your
plugin, install it together with the test requirements of the application and run, in the
repository of the application:

```bash
pip install "./app[tests]"
pytest tests/test_plugin_contract.py
```

The names of the tests end with the name of the plugin, e.g.
`test_example_archive[module_my_property]`. They check that

* `information` is an instance of `SISSOSubPackage`, with all the fields of the expected
  types;
* the name of the target property contains the unit in parentheses;
* the names of the demo projects are valid project names;
* the default atomic features exist, and the MLI range is a valid window;
* the names of the plugin are unique among the installed plugins;
* the archive with the example files exists and is not empty;
* `update_active_learning_goal` returns a number, and the two workflow methods accept the
  arguments the application calls them with;
* `auto_load_demo_example` saves the example data into a project (an in-memory database
  is used) so that it can be loaded back; the spreadsheets have the `material` column and
  the target property; for a structural template, there is a column with known chemical
  elements for each of the template atoms.

The workflow methods themselves are not called: running FHI-aims is not a part of
the tests.

## Running the whole workflow

The end-to-end test of the application, `tests/e2e/test_workflow.py`, calls the callbacks
of the pages in the order a user triggers them, with an in-memory database
([mongomock](https://github.com/mongomock/mongomock)) and the **Copy** calculation method.
It can be used as a template for the test of the whole workflow with your plugin and its
example data; neither MongoDB nor FHI-aims is needed for it.

Finally, go through the demo project of the plugin in the running application, see the
[walkthrough](../usage/walkthrough.md).
