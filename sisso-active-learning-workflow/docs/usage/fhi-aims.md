# Calculations with FHI-aims

With the **FHI-aims Workflow** calculation method, the target property of an acquired
material is calculated with FHI-aims instead of being copied from the spreadsheet.

!!! warning "This page is written from the source code"

    The procedure described here follows the code of the application and of the plugins,
    but it has not been verified with an actual FHI-aims run for this version of the
    documentation.

## What is needed

* FHI-aims installed on the machine where the calculations are run (the *worker* of the
  jobflow-remote project).
* atomate2 configured for FHI-aims, in the environment in which the jobs are executed:
    * the command that runs FHI-aims, the `AIMS_CMD` setting of atomate2
      (in `~/.atomate2.yaml`), e.g. `AIMS_CMD: mpirun -n 8 aims.x > aims.out`;
    * the folder with the species defaults of FHI-aims, the `AIMS_SPECIES_DIR` setting of
      pymatgen (`pmg config --add AIMS_SPECIES_DIR /path/to/species_defaults/defaults_2020`).

    See the tutorial on the
    [FHI-aims workflows with atomate2](https://workflows-with-atomate2-fhi-aims-club-tutorials-a0acc2efc2fba83.gitlab.io/)
    for the details.
* The jobflow-remote project of the application
  [set up](../installation/jobflow-remote.md), with its runner started:

    ```bash
    jf runner start
    ```

* A plugin that implements the workflow for the target property, see
  [Writing the workflow](../plugins/workflow.md).

## What happens in an iteration

1. A material is selected with the acquisition strategy, and its structure is created:
   with a structural template, the template atoms are replaced by the elements of the
   material, and the structure is written to
   `fhiaims_folder/<iteration>/geometry.in` in the folder of the project.
2. The application calls the plugin to submit the workflow for this structure. The plugin
   creates an atomate2 flow and submits it to the jobflow-remote project.
3. The names and the identifiers of the jobs of the flow are saved in the project.
   While the calculation is running, the **Active Learning** page shows the table with
   the state of each of the jobs, updated every ten seconds, and the
   **next material** button shows *Simulation running...*
4. The application calls the plugin to get the result. The plugin waits until the output
   of the flow is available in the job store of jobflow-remote, and returns the value of
   the target property.
5. The FHI-aims output files (`aims.out.gz`) of the relaxation jobs of the flow are
   fetched from the working directories of the jobs on the worker, and saved in the
   project. They are available in the **Downloads** page.
6. The value of the target property is assigned to the material, the material is moved to
   the calculated materials, and a new SISSO model is trained.

## Following the calculations

The jobs can also be followed with the command line interface of jobflow-remote:

```bash
jf job list
jf flow list
jf job info <job id>
```

## Computing time

The total time shown below the navigation is the sum of the run times of all the jobs
submitted from the application, in all the projects, plus ten minutes per workflow as an
estimate of the overhead of starting and stopping the computing nodes.

## If a calculation fails

The application waits until the plugin returns the result of the workflow. A plugin
typically waits for the output of the flow, so if a job fails, the iteration does not
finish, and the **next material** button stays disabled.

If the plugin raises an exception instead (e.g. because it has detected a failed job), the
iteration is cancelled: the page shows the error, and the next material can be acquired.

* Find the reason with `jf job list` and `jf job info <job id>`.
* If the problem can be fixed (e.g. a wrong setting of the worker), rerun the job with
  `jf job rerun <job id>`; the iteration continues when the workflow is completed.
