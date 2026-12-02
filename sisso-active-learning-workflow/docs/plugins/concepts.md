# Concepts

The application itself knows nothing about a particular materials property. Everything
that is specific to a target property is provided by a *plugin*:

* the name of the target property and of the type of the project;
* the example data and the demo project;
* the texts shown in the pages of a demo project;
* the features selected by default;
* whether the property is maximized or minimized, and the goal of the active learning;
* the workflow that calculates the property of a new material.

A new use case – another property, another class of materials, another workflow – is
added by writing a plugin, without changing the application.

## Plugins are namespace packages

A plugin is a separate Python package, with its own `pyproject.toml`, that adds
a subpackage to the `sisso_active_learning_workflow_modules`
[namespace package](https://packaging.python.org/en/latest/guides/packaging-namespace-packages/):

```text
my-plugin/
├── pyproject.toml
└── src/
    └── sisso_active_learning_workflow_modules/    # no __init__.py here
        └── module_my_property/
            ├── information.py                     # defines the `information` object
            └── assets/
                ├── example.tar.gz                 # example files offered for download
                └── example/
                    ├── existing_results.csv       # calculated materials
                    ├── candidate_space.csv        # candidate materials
                    └── template.geometry.in       # structural template
```

The `sisso_active_learning_workflow_modules` folder is shared by all the installed
plugins, therefore it must not contain an `__init__.py` file.

## How the plugins are discovered

When the application starts, it lists the subpackages of
`sisso_active_learning_workflow_modules` (the folders whose names do not start with an
underscore). For each of them it imports the `information` module and takes the
`information` object from it – an instance of a subclass of `SISSOSubPackage`, which
holds the data of the plugin and implements its methods.

All the plugins installed in the environment of the application are used: each of them
adds a demo project and a type of project to the **Start** page. No registration or
configuration is needed.

!!! note "Plugins written for the earlier versions"

    The module was called `informations.py` before. Plugins with this name of the module
    are still loaded.

## Existing plugins

The plugins in the [`modules`](https://github.com/NOMAD-at-BIFOLD/SISSO-AL-app/tree/main/modules) folder of the repository can be used as
examples, see the [list](../installation/install.md#a-plugin).

## What is next

* [Step by step](step-by-step.md): create a plugin from scratch.
* [Reference](reference.md): all the fields and methods of a plugin.
* [Writing the workflow](workflow.md): calculate the target property with FHI-aims.
* [Testing a plugin](testing.md).
