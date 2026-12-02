# Installing the application

## The application

The Python package of the application resides in the `app` folder of the repository.
Activate the environment with `sissopp` (see the [prerequisites](prerequisites.md)), clone
the repository and install the package:

```bash
git clone https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-active-learning-workflow.git
cd sisso-active-learning-workflow
pip install ./app
```

This also installs the Python dependencies of the application, among them
[Dash](https://dash.plotly.com), [atomate2](https://github.com/materialsproject/atomate2)
with the FHI-aims support, and
[jobflow-remote](https://matgenix.github.io/jobflow-remote/).

Optional extras:

| Extra    | Installs                                      | Command                          |
|----------|-----------------------------------------------|----------------------------------|
| `celery` | Celery and Redis support for background tasks | `pip install "./app[celery]"`    |
| `tests`  | what is needed to [run the tests](../development/testing.md) | `pip install "./app[tests]"` |
| `docs`   | what is needed to build this documentation    | `pip install "./app[docs]"`      |

## A plugin

The application itself does not define any target property. At least one
[plugin](../plugins/concepts.md) has to be installed into the same environment, after the
application. These plugins are available in the
[SISSO Web App](https://gitlab.com/FHI-aims-club/sisso-web-app) group:

| Plugin | Target property |
|--------|-----------------|
| [sisso-al-module_bulk-modulus](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_bulk-modulus) | bulk modulus of cubic ABO3 perovskites |
| [sisso-al-module_bulk-modulus-double-perovskites](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_bulk-modulus-double-perovskites) | bulk modulus of A2BB'O6 double perovskites |
| [sisso-al-module_cohesive-energy](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_cohesive-energy) | cohesive energy of cubic ABO3 perovskites |
| [sisso-al-module_pourbaix-energy](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_pourbaix-energy) | Pourbaix free energy of oxides (stability in acid) |

A plugin can be installed directly from its repository, for example

```bash
pip install git+https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_bulk-modulus.git
```

or from a clone of the repository:

```bash
git clone https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_bulk-modulus.git
pip install ./sisso-al-module_bulk-modulus
```

Several plugins can be installed side by side. To use your own target property,
[create a plugin](../plugins/concepts.md).

All the installed plugins are discovered when the application starts, and appear in the
**Start** page.

## Checking the installation

The installation provides the `sisso-app` command:

```bash
sisso-app --help
```

```text
usage: sisso-app [-h] [--host HOST] [--port PORT]

Run the SISSO active learning workflow web application.

options:
  -h, --help   show this help message and exit
  --host HOST  host name or IP address to listen on (default: 127.0.0.1)
  --port PORT  port to listen on (default: 8054)
```

Before the application is [started](../usage/running.md), jobflow-remote has to be
[set up](jobflow-remote.md).

## Installing for development

To work on the code of the application, install it in the editable mode, so that the changes
in the sources are used without reinstalling:

```bash
pip install -e "./app[tests]"
```

!!! note

    The `sisso-app` command is created when the package is installed. If you have an older
    editable installation without this command, run `pip install -e ./app` again.
