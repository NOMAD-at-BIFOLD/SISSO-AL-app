# Configuration

## Settings

The settings of the application are read from the `~/.sisso-active-learning-workflow.yaml`
file. The file is optional: without it, the defaults are used.

```yaml
MONGODB_URI: mongodb://localhost:27017/
MONGODB_DATABASE: sisso-active-learning
JOBFLOW_PROJECT: local
```

| Setting            | Default                      | Description                                                                 |
|--------------------|------------------------------|-----------------------------------------------------------------------------|
| `MONGODB_URI`      | `mongodb://localhost:27017/` | URI of the MongoDB server storing the projects of the application           |
| `MONGODB_DATABASE` | `sisso-active-learning`      | name of the MongoDB database storing the projects of the application        |
| `JOBFLOW_PROJECT`  | not set                      | name of the jobflow-remote project used to run the calculations; if not set, the default project of jobflow-remote is used |
| `DEBUG`            | `false`                      | run the development server in the debug mode, see [Deployment and security](../deployment.md) |

## Environment variables

Each of the settings can also be given as an environment variable with the `SISSO_AL_`
prefix. The environment variables take precedence over the settings file:

```bash
export SISSO_AL_JOBFLOW_PROJECT=local
sisso-app
```

Another settings file is used if its path is given in the `SISSO_AL_CONFIG_FILE` variable:

```bash
SISSO_AL_CONFIG_FILE=/path/to/settings.yaml sisso-app
```

## Background tasks

Featurizing, model training and active learning take from seconds to hours, so they are
run as [background callbacks](https://dash.plotly.com/background-callbacks) of Dash.

* By default, the tasks are managed with a disk cache, which is created in the `cache`
  folder of the directory the application is started from. This is fine for a single user
  on a single machine.
* For a deployment, [Celery](https://docs.celeryq.dev) with [Redis](https://redis.io) can
  be used instead. Install the application with the `celery` extra and set the `REDIS_URL`
  environment variable, e.g. `REDIS_URL=redis://localhost:6379`. A Celery worker has to
  be started for the tasks to be executed.

## Where the data is stored

| Data                                             | Location                                                         |
|--------------------------------------------------|------------------------------------------------------------------|
| projects: spreadsheets, settings, states, results | the MongoDB database of the application                          |
| working files of the projects (uploads, SISSO runs, archives for download) | `sisso_active_learning_workflow_files/project/app_uploaded_files/<project name>` in the system temporary directory |
| jobs and outputs of the workflows                | the databases of the jobflow-remote project                      |
| cache of the background tasks                    | the `cache` folder of the current directory                      |

!!! warning

    The working files of a project are needed while the project is in use: for example,
    the reports of the models are read from the SISSO runs in this folder. Do not clean
    the temporary directory while you are working on a project.
