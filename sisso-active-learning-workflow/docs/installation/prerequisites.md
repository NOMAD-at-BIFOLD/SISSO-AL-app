# Prerequisites

The application is a Python package, but some of the software it needs can not be
installed with `pip` and has to be set up separately.

| Software       | Needed for                                    | Required                                  |
|----------------|-----------------------------------------------|-------------------------------------------|
| SISSO++        | training the SISSO models                     | yes (the application starts without it)   |
| MongoDB        | storing the projects and the results          | yes                                       |
| jobflow-remote | running and monitoring the calculations       | yes, see [its setup](jobflow-remote.md)   |
| FHI-aims       | calculating the property of new materials     | no                                        |

Python 3.11 or newer is required. The application is developed and tested on Linux.

## SISSO++

[SISSO++](https://gitlab.com/sissopp_developers/sissopp) with its Python bindings
(the `sissopp` package) is not available on PyPI. The simplest way is to install it from
`conda-forge`, into the environment the application will be installed in. If you do not
have `conda` yet, we recommend [Miniforge](https://github.com/conda-forge/miniforge).

```bash
conda create -n sisso-app -c conda-forge python=3.12 sissopp
conda activate sisso-app
```

`conda-forge` provides `sissopp` for Linux only. On other platforms, or if you need a
build tuned for your machine, [build it from source](https://sissopp_developers.gitlab.io/sissopp/quick_start/Installation.html).

!!! note "The application starts without SISSO++"

    If `sissopp` can not be imported, the application still starts and shows a message
    at the top of every page, but the models can not be trained.

!!! warning "Abort at exit in a shell with the Intel oneAPI environment"

    If the environment of Intel oneAPI (`setvars.sh`) is loaded in the shell, a Python
    process that has imported `sissopp` aborts when it exits (`double free or corruption`,
    exit code 134). The MPI library of the conda environment then loads the libfabric
    providers of Intel MPI, given in the `FI_PROVIDER_PATH` variable, which bring in
    a second copy of libfabric. The results are not affected, but the exit code of scripts
    and of the application itself is not zero. To avoid it, start the application from
    a shell without the oneAPI environment, or unset the variable:

    ```bash
    unset FI_PROVIDER_PATH
    ```

## MongoDB

[MongoDB](https://www.mongodb.com) is used both by the application and by jobflow-remote.
Install the MongoDB Community Server following the
[official instructions](https://www.mongodb.com/docs/manual/installation/) for your
system. On Ubuntu 24.04, for example:

```bash
sudo apt-get install gnupg curl
curl -fsSL https://www.mongodb.org/static/pgp/server-8.0.asc | \
    sudo gpg -o /usr/share/keyrings/mongodb-server-8.0.gpg --dearmor
echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-8.0.gpg ] https://repo.mongodb.org/apt/ubuntu noble/mongodb-org/8.0 multiverse" | \
    sudo tee /etc/apt/sources.list.d/mongodb-org-8.0.list
sudo apt update
sudo apt install -y mongodb-org
sudo systemctl enable --now mongod
```

By default, the application uses the `sisso-active-learning` database of the server running
on `localhost:27017`. Another server or database is set in the
[configuration](configuration.md).

## FHI-aims

[FHI-aims](https://fhi-aims.org) is needed only if the target property of new materials
is to be calculated from the application. It is distributed under its own license and is
not a part of this package. Without it, the application can still be used with
precalculated data, see [Calculations with FHI-aims](../usage/fhi-aims.md).
