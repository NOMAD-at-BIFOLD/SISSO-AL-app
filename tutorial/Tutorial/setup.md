# Setup

This page is the short version for a Linux machine. If a step does not work, follow the
[installation chapter of the documentation](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/installation/prerequisites/),
which explains each of them.

## 1. An environment with SISSO++

SISSO++ is installed from `conda-forge` (if you do not have `conda`, install
[Miniforge](https://github.com/conda-forge/miniforge) first):

```bash
conda create -n sisso-app -c conda-forge python=3.12 sissopp
conda activate sisso-app
```

## 2. The application and the plugin

The application itself does not know any materials property. The bulk modulus of
perovskites, together with the dataset of this tutorial, comes with a plugin:

```bash
pip install "git+https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-active-learning-workflow.git#subdirectory=app"
pip install git+https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-al-module_bulk-modulus.git
```

## 3. MongoDB and jobflow-remote

The application stores the projects in a [MongoDB](https://www.mongodb.com) database on
`localhost:27017`. Install the MongoDB Community Server with the
[instructions for your system](https://www.mongodb.com/docs/manual/installation/); if you
have Docker, this is enough for the tutorial:

```bash
docker run -d --name sisso-mongo -p 127.0.0.1:27017:27017 mongo:8
```

The application also needs a jobflow-remote project, even though no calculations are run in
this tutorial. Create `~/.jfremote/local.yaml` with the content given in
[Setting up jobflow-remote](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/installation/jobflow-remote/#a-local-project)
(change `work_dir` to a folder you can write to), and initialize it:

```bash
jf admin upgrade
```

## 4. Start

```bash
sisso-app
```

Open <http://127.0.0.1:8054/dash/> in a browser and go to the **Start** page. The list of
the demo projects should contain *Actively Search Perovskites with Large Bulk Modulus*.

!!! tip "If something does not work"

    The usual problems (a red message about SISSO++, an empty list of demo projects, errors
    about the database) are listed in
    [Running the application](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/usage/running/#if-something-does-not-work).
