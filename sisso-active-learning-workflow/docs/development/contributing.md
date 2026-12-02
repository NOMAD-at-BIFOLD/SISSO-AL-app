# Contributing

Contributions are welcome: bug reports, improvements of the application and of the
documentation, and new plugins.

## Setting up

1. Install the [prerequisites](../installation/prerequisites.md).
2. Clone the repository and install the application in the editable mode with the extras
   for the tests and for the documentation:

    ```bash
    pip install -e "./app[tests,docs]"
    ```

## Making a change

* Create a branch for the change.
* Add or update the tests: a unit test for a change in a helper, and a check in the
  end-to-end test for a change in the behaviour of a page.
* Run the tests, `pytest tests`. If you have `sissopp` installed, the end-to-end tests
  are run as well.
* Update the documentation if the change is visible to the users or to the authors of
  the plugins, and add an entry to `CHANGELOG.md`.
* Open a merge request. The [pipeline](ci.md) has to pass.

## The documentation

The documentation is written in Markdown and built with
[MkDocs](https://www.mkdocs.org) and
[Material for MkDocs](https://squidfunk.github.io/mkdocs-material/). To preview it
while writing:

```bash
mkdocs serve
```

and to build it the way the pipeline does:

```bash
mkdocs build --strict
```

## Changes that affect the plugins

The plugins depend on the `SISSOSubPackage` class, on the functions listed in the
[plugin reference](../plugins/reference.md#helper-functions), and on the names of the
documents of a project. Keep them backward compatible when possible, and describe the
changes that are not.
