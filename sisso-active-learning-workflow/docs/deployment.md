# Deployment and security

## Who the application is for

The application is meant to be used by a single user, or by a group of users who trust
each other. It has **no user management**:

* anyone who can reach the application can create projects and start calculations;
* anyone who knows the name of a project can open and modify it. The names of the demo
  projects contain a random identifier, but the names of the other projects are chosen
  by the users and can be guessed.

Therefore, do not expose the application to an untrusted network. If it has to be
accessible remotely, put it behind a reverse proxy that authenticates the users
(e.g. [nginx](https://nginx.org) with HTTP authentication or a single sign-on proxy),
and let the application listen on `localhost` only.

## What the application protects against

* **Project names** are validated wherever they are used: they can contain only letters,
  digits, underscores, hyphens and dots. The names are used in the paths of the files and
  in the database queries, so this prevents a request from reading or writing outside of
  the folder of its project, or from addressing the projects of others with a database
  operator in place of the name.
* **The names of the files** written to the folder of a project are fixed by the
  application, they are not taken from the names of the uploaded files.
* **The connections to the workers** (to fetch the FHI-aims outputs) are made by
  jobflow-remote, with the connection settings of the worker in its project.

It does not limit the size of the uploaded files or the number of the calculations
a user can start.

## The server

`sisso-app` starts the development server of Flask. By default it listens on `localhost`
only, which is the right choice for a personal installation.

For a deployment, serve the application with a production WSGI server, such as
[gunicorn](https://gunicorn.org) or [waitress](https://docs.pylonsproject.org/projects/waitress/).
The WSGI application object is

```text
sisso_active_learning_workflow.app:server
```

and the pages are served under the `/dash/` path. With several server processes, use
Celery and Redis for the [background tasks](installation/configuration.md#background-tasks).

!!! note

    The application has been developed and tested with the development server. A setup
    with a production server is not covered by its tests.

## The debug mode

With the `DEBUG` [setting](installation/configuration.md) the development server is run
in the debug mode: the application is reloaded when its code changes, and an interactive
debugger is opened in the browser when an error occurs.

!!! danger

    The debugger allows to execute arbitrary code on the server. The debug mode is
    switched off by default, and must never be used if the application is accessible by
    anybody else.

## The data

* The data of the projects is stored in MongoDB. Protect the database with the means of
  MongoDB (authentication, network access). The URI of the server, which can contain
  the credentials, is given in the settings file – make it readable by its owner only.
* The working files of the projects are stored in the system temporary directory, which is
  usually readable by all the users of the machine.
* The cache of the background tasks is created in the `cache` folder of the directory the
  application is started from. Start the application from a directory that only you can
  write to.

<!--
## Deployment with GIMS

The application can be embedded into GIMS: the Dash application
is created with a Flask server provided by the host application,

    from sisso_active_learning_workflow.app import create_sisso_active_learning_workflow_app
    app = create_sisso_active_learning_workflow_app(server, "/dash/")

TODO: describe the setup of the cluster and the integration with GIMS.
-->
