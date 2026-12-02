# Writing the workflow

To calculate the target property of the acquired materials with FHI-aims, a plugin
implements two methods: one submits a workflow for a material, the other one waits for
the workflow and returns the value of the property.

!!! warning "This page is written from the source code"

    The example follows the code of the existing plugins, but it has not been verified
    with an actual FHI-aims run for this version of the documentation.

The workflows are [jobflow](https://materialsproject.github.io/jobflow/) flows, usually
built from the FHI-aims jobs of [atomate2](https://github.com/materialsproject/atomate2).
See the tutorial on the
[FHI-aims workflows with atomate2](https://workflows-with-atomate2-fhi-aims-club-tutorials-a0acc2efc2fba83.gitlab.io/)
for how to create and to run them.

## Submitting the flow

The example relaxes the structure of the material and uses the total energy of the relaxed
structure as the target property.

```python
from atomate2.aims.jobs.core import RelaxMaker
from jobflow_remote import submit_flow
from pymatgen.io.ase import AseAtomsAdaptor

from sisso_active_learning_workflow.helper import SETTINGS
from sisso_active_learning_workflow.helper.helper_mongodb import save_j_id

# parameters of the FHI-aims calculations
parameters = {
    "species_dir": "light",
    "k_grid": [7, 7, 7],
}


def submit_relaxation(atoms):
    structure = AseAtomsAdaptor.get_structure(atoms)
    flow = RelaxMaker.full_relaxation(user_params=parameters).make(structure)
    # submit to the jobflow-remote project of the application
    j_id = submit_flow(flow, project=SETTINGS.JOBFLOW_PROJECT)
    # add the run time of the flow to the total time shown in the application
    save_j_id(j_id)
    return flow
```

* The flow has to be submitted to the jobflow-remote project the application uses,
  `SETTINGS.JOBFLOW_PROJECT`: the application looks for the jobs of the flow in this
  project.
* `submit_flow` also accepts the worker, the resources and the execution configuration
  of the jobs, see the
  [jobflow-remote documentation](https://matgenix.github.io/jobflow-remote/).

## Getting the output

```python
import time

from sisso_active_learning_workflow.helper.helper_jobflow import get_jobstore


def get_energy(flow):
    jobstore = get_jobstore()
    jobstore.connect()
    output = None
    while output is None:
        try:
            # the output of the last job of the flow
            output = jobstore.get_output(flow.jobs[-1].uuid)
        except Exception:
            time.sleep(10)
    return output["energy"]
```

`get_jobstore` returns the job store of the jobflow-remote project of the application.
The output of a job is available there when the job is completed, so the function polls
the store until it gets the output.

## The methods of the plugin

```python
@dataclass
class SISSOSubPackage_thismodule(SISSOSubPackage):
    ...

    def query_new_material_submit_flow(self, atoms=None, formula=None, directory=None, session_id=None):
        return submit_relaxation(atoms)

    def query_new_material_output(self, flow=None, formula=None, directory=None, session_id=None):
        return get_energy(flow)
```

The value returned by `query_new_material_output` has to be in the units of the target
property of the plugin, and consistent with the values in the spreadsheets.

## FHI-aims output files

After the workflow is finished, the application fetches the `aims.out.gz` file from the
working directory of each job of the flow whose name is `EOS equilibrium relaxation` or
contains `Relaxation calculation`, and saves it into the project. These are the files in
the archive of the **Download aims output** button.

## Things to keep in mind

* The two methods are called one after the other in a background task of the application.
  `query_new_material_output` blocks this task until the workflow is finished – this is
  expected.
* If a job of the flow fails, the function above waits forever. Consider checking the
  states of the jobs and raising an exception for a failed flow: the application then
  cancels the iteration, shows the error in the page, and lets the user go on.
* For structures taken from a structural database (`use_template_geometry=False`), `atoms`
  is `None`: get the structure from the database in the folder of the project
  (`directory / "structural_database.db"`) by the `formula`.
