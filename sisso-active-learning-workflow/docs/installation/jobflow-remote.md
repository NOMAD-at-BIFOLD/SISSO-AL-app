# Setting up jobflow-remote

The FHI-aims workflows are run with [atomate2](https://github.com/materialsproject/atomate2),
and the jobs of the workflows are managed by
[jobflow-remote](https://matgenix.github.io/jobflow-remote/). The application also asks
jobflow-remote for the states of the jobs and for the computing time used so far, so a
jobflow-remote *project* has to be configured even if no calculations are going to be run.

## A local project

The simplest setup runs the jobs on the machine the application runs on. Put the following
into `~/.jfremote/local.yaml`, and change `work_dir` to a folder you can write to:

```yaml
name: local
log_level: debug
workers:
  local_shell: # A local worker running in the shell
    scheduler_type: shell
    work_dir: /home/user/atomate2
    pre_run: ""
    type: local
    # Limit the number of local jobs. Since there is no queue they can all
    # start simultaneously otherwise
    max_jobs: 3
queue:
  store:
    type: MongoStore
    host: localhost
    database: atomate2
    collection_name: queue
exec_config: {}
jobstore:
  docs_store:
    type: MongoStore
    database: atomate2
    host: localhost
    port: 27017
    collection_name: outputs
  additional_stores:
    data:
      type: GridFSStore
      database: atomate2
      host: localhost
      port: 27017
      collection_name: outputs_blobs
```

Then initialize the database of the project:

```bash
jf admin upgrade
```

`jf project check` verifies that the workers and the databases of the project can be
reached.

## Remote workers

To run the calculations on a cluster, add a worker of the `remote` type with the host,
the user and the scheduler of the cluster to the project, as described in the
[jobflow-remote documentation](https://matgenix.github.io/jobflow-remote/user/install.html).
The application uses the connection settings of the worker (host, port, keys, gateway)
to fetch the FHI-aims output files.

## Selecting the project

If there is more than one project in `~/.jfremote`, tell the application which one to use
with the `JOBFLOW_PROJECT` [setting](configuration.md):

```yaml
JOBFLOW_PROJECT: local
```

If the setting is not given, the default project of jobflow-remote is used.

!!! note

    The plugins submit their workflows to the same project, see
    [Writing the workflow](../plugins/workflow.md).

## Running the calculations

The jobs submitted by the application are picked up by the jobflow-remote *runner*, which
has to be running for the calculations to proceed:

```bash
jf runner start
```

More about it in [Calculations with FHI-aims](../usage/fhi-aims.md).
