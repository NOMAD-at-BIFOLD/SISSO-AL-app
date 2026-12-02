# Running the application

## Starting

Make sure that MongoDB is running and that jobflow-remote is
[set up](../installation/jobflow-remote.md), then start the application:

```bash
sisso-app
```

and open <http://127.0.0.1:8054/dash/> in a browser. The application is stopped with
`Ctrl+C` in the terminal.

| Option        | Default     | Description                              |
|---------------|-------------|------------------------------------------|
| `--host HOST` | `127.0.0.1` | host name or IP address to listen on     |
| `--port PORT` | `8054`      | port to listen on                        |

For example, to use another port:

```bash
sisso-app --port 8080
```

`python -m sisso_active_learning_workflow.app` does the same as `sisso-app`.

!!! warning

    `sisso-app` starts a development server meant for one user on their own computer.
    Read [Deployment and security](../deployment.md) before making the application
    accessible to others.

## The window of the application

![The start page with the navigation on the left](../assets/screenshots/start.png)

The navigation on the left lists the pages in the order they are used. A page becomes
available when the previous step is finished: **Upload** after a project is opened,
**Featurizing** after all the files are uploaded, **Model Training** after the features are
selected, and **Active Learning** after a model is trained. **Downloads** is available as
soon as a project is opened.

Below the navigation there are:

* the name of the current project;
* the total time used by all the calculations run from the application so far;
* the **Contact Us** button.

Most of the titles and controls have an info button (ⓘ) next to them, which opens
a description.

## Projects

All the work is organized in *projects*. A project has a name, which is chosen when the
project is created, and a type, which is the target property defined by one of the
installed [plugins](../plugins/concepts.md).

The name of the project is all that is needed to open the project again: it is not
protected by a password. Project names can contain only letters, digits, underscores,
hyphens and dots.

The state of a project is saved in the database after every step, so the browser can be
closed at any time; the project is continued by loading it again in the **Start** page.

## If something does not work

* **A red message about SISSO++ at the top of the page**: `sissopp` is not installed in
  the environment of the application, see the [prerequisites](../installation/prerequisites.md).
* **The demo project and project type lists are empty**: no plugin is installed, see
  [Installing the application](../installation/install.md#a-plugin).
* **The total time is not shown, errors about a project in the terminal**: jobflow-remote
  is not configured or the selected project does not exist, see
  [Setting up jobflow-remote](../installation/jobflow-remote.md).
* **Errors about the connection to `localhost:27017`**: MongoDB is not running, or
  the application is [configured](../installation/configuration.md) to use another server.
* **A red message that the model training or an iteration has failed**: the step can be
  started again. The message shows the error; the full traceback is printed in
  the terminal the application was started from.
* **A button keeps showing "running"**: the long-running steps are executed in the
  background, and the page is updated every ten seconds. If the application was stopped
  while a step was running, the project stays marked as running, see
  [below](#a-step-interrupted-by-stopping-the-application).

### A step interrupted by stopping the application

If a step fails, the application sets the project back so that the step can be repeated.
It can not do that if the application itself is stopped or killed in the middle of a step:
the project then stays in the *running* state, with the button of the step disabled.
To unblock such a project, set the `state` field of its `workflow_state.json` document in
the database to the state before the step: `featurizing` for the model training,
`test_sisso_finish` for the first iteration of the active learning, or `FHIaims_finish`
for a later iteration.
