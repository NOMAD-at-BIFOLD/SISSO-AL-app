"""
information.py

The plugin of the SISSO active learning web application for the discovery of oxides that
are stable in acid: the target property is the Pourbaix free energy. The energies of
the phases needed for it are calculated with FHI-aims, with jobs of atomate2 submitted with
jobflow-remote, and stored in the structural database of the project.
"""

import base64
import os
import tarfile
import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from ase.db import connect
from atomate2.aims.jobs.core import StaticMaker
from jobflow import Flow
from jobflow_remote import submit_flow
from pymatgen.io.aims.sets.core import StaticSetGenerator
from pymatgen.io.ase import AseAtomsAdaptor

from sisso_active_learning_workflow.helper import SETTINGS
from sisso_active_learning_workflow.helper.helper_jobflow import get_jobstore
from sisso_active_learning_workflow.helper.helper_mongodb import (
    load_large_content_from_db,
    save_df_in_db,
    save_j_id,
    save_large_content_in_db,
)
from sisso_active_learning_workflow.helper.sisso_subpackages import (
    SISSOSubPackage,
    save_file,
)
from sisso_active_learning_workflow_modules.module_pourbaix_energy.free_energy import (
    formulas_need_calculated,
    get_pourbaix_energy,
    update_energy,
)

ASSETS = Path(__file__).parent / "assets"


def get_flow_calculate_multiple_structures(list_formulas, db_name):
    db = connect(db_name)
    list_atoms = [db.get(formula=formula).toatoms() for formula in list_formulas]
    list_jobs = []
    for atoms in list_atoms:
        pmg_structure = AseAtomsAdaptor.get_structure(atoms)
        job = StaticMaker(
            input_set_generator=StaticSetGenerator(
                # "species_dir" is the name of the folder with the species defaults inside
                # of the folder given in the AIMS_SPECIES_DIR setting of pymatgen
                user_params={"species_dir": "lightdense",
                             "k_grid": [2,2,2]}
            )
        ).make(pmg_structure)
        list_jobs.append(job)
    flow = Flow(list_jobs)
    if list_jobs:
        # submit to the jobflow-remote project of the app; the resources of the jobs
        # are taken from the configuration of the worker
        j_id = submit_flow(flow, project=SETTINGS.JOBFLOW_PROJECT)
        # save flow db ids into the database
        save_j_id(j_id)
    return flow

def get_multiple_structures_output(flow, list_formulas, db_name):
    js = get_jobstore()
    js.connect()

    output = None
    while output is None:
        try:
            tmp = []
            for job in flow.jobs:
                tmp.append(js.get_output(job.uuid))
            output = tmp
        except Exception:
            time.sleep(10)
    for formula, out in zip(list_formulas, output):
        energy = out['output']['energy']
        update_energy(formula, energy, db_name)

    # Run the flow or job and ensure that it finished running successfully
    return

@dataclass
class SISSOSubPackage_thismodule(SISSOSubPackage):
    def auto_load_demo_example(self, session_id):
        df1 = pd.read_csv(
            Path(__file__).parent / "assets/example/existing_results.csv"
        )
        save_df_in_db(df1, "calculated_materials_0.csv", session_id)
        df2 = pd.read_csv(
            Path(__file__).parent / "assets/example/candidate_space.csv"
        )
        save_df_in_db(df2, "candidate_materials_0.csv", session_id)
        # the structural database is kept only in the archive with the example files
        with tarfile.open(ASSETS / "example.tar.gz") as archive:
            database = archive.extractfile("example/structural_database.db").read()
        content3 = "data:application/octet-stream;base64," \
          + base64.b64encode(database).decode("utf-8")
        save_file(content3, "structural_database.db", session_id)
        save_large_content_in_db(content3, "structural_database.db", session_id)
        data3 = content3
        name3 = "structural_database.db"
        return df1, df2, content3, data3, name3
    def update_active_learning_goal(self, list_goals, all_values, this_value):
        return all_values.min()

    def query_new_material_submit_flow(self, atoms=None, formula=None, directory=None, session_id=None):
        db_dir = os.path.join(directory, "structural_database.db")
        if not os.path.exists(db_dir):
            content = load_large_content_from_db("structural_database.db", session_id)
            save_file(content, "structural_database.db", session_id)
        list_formulas = formulas_need_calculated(formula, db_dir)
        flow = get_flow_calculate_multiple_structures(list_formulas, db_dir)
        return flow
    
    def query_new_material_output(self, flow=None, formula=None, directory=None, session_id=None):
        db_dir = os.path.join(directory, "structural_database.db")
        if not os.path.exists(db_dir):
            content = load_large_content_from_db("structural_database.db", session_id)
            save_file(content, "structural_database.db", session_id)
        list_formulas = formulas_need_calculated(formula, db_dir)
        if list_formulas:
            get_multiple_structures_output(flow, list_formulas, db_dir)
        ret = get_pourbaix_energy(formula, db_dir)
        return ret

information = SISSOSubPackage_thismodule(
    name = "Pourbaix Free Energy",
    demo_name = "demo-session-pourbaix-energy",
    target_name = "g_pbx (eV/atom)",
    description = "",
    input_demo_session_label = "Actively Search Oxides with Desired Electrochemical Stability.",
    description_md_1 = "* **Actively Search Oxides with Desired Electrochemical Stability:** Leverage Artificial Intelligence-guided active search to identify oxides with desired electrochemical stability for its stability in acid environment.",
    description_md_upload = """
##### **Demo Session: Actively Search Oxides with Desired Electrochemical Stability**
Welcome to the **demo session** for the active exploration of oxides with desired electrochemical stability. The electrochemical stability is quantified by Pourbaix free energy. Pourbaix free energy is a measure of the thermodynamic stability of a material in an aqueous environment as a function of pH and electrode potential. It determines whether the material will remain stable, dissolve, or form new phases under specified electrochemical conditions.
It is a challenge to find materials that are stable in an acidic environment, which is the focus of this demonstration. By leveraging computational tools and machine learning models, we aim to actively explore oxides that exhibit desirable electrochemical stability in acidic conditions. 
Through this demonstration, we will showcase how Pourbaix free energy calculations and data-driven techniques can be combined to streamline the search for such stable materials. Let’s get started!
* Data Uploaded: We have preloaded all necessary data for your convenience.
* Download Example: Click the Download Example button below to obtain sample files and review the data structure.

Click the **Next** button at the bottom to proceed.

---
""",
    description_md_featurizing = """
##### **Demo Session: Actively Search Oxides with Desired Electrochemical Stability**
Welcome to the **demo session** for the active exploration of oxides with desired electrochemical stability. The artificial intelligence method we utilize in this app is SISSO. Please click the info button next to **SISSO** to learn more about SISSO.

The first step in using SISSO is to select the primary features. In this app, you can choose features from **User Provided Features** and/or **Predefined Atomic Features**.

In this demo, we have pre-selected several features for you. Scroll down to the bottom and click the **Select Features and Continue** button to proceed.

- This step takes about 30 seconds.

---
""",
    default_atomic_features_list = [
        "atomic_r_val",
        "atomic_r_val_1",
        "atomic_ea",
        "atomic_ip",
    ],
    default_preload_user_provided_features_list = [],
    description_md_model_training = """
##### **Demo Session: Actively Search Oxides with Desired Electrochemical Stability**

Welcome to the **demo session** for the active exploration of oxides with desired electrochemical stability. On this page, we will train a **SISSO** model using your dataset.

##### **Selected Primary Features**

Under **Selected Primary Features**, the primary features chosen from the **Featurizing** page are listed for your review. 

##### **SISSO Parameters**

Similar to other AI methods, SISSO has input parameters that control the training process and model complexity. We have preselected these parameters for you, and you can review them by clicking the **Show SISSO Parameters** button.

##### **Model Training**

1. **Initiate Training:**
   - Click the **Model Training** button to start training the SISSO model.
   
2. **Processing Time:**
   - Wait for approximately **10 seconds** while the code generates the SISSO model and a comprehensive report.
   
3. **Understanding the Model:**
   - The resulting SISSO model is a **two-dimensional** model. These two dimensions represent primary features combined through mathematical operators, making the model **explainable** and easy to interpret.

4. **Additional Results**

   - A **correlation plot** and a **materials property map** are also provided in the results. These visualizations help you understand the relationships between features and properties, and explore the distribution of materials within the property space.


After review the report, please click the **Next** button to proceed. 

---
""",
    description_md_active_learning="""
##### **Demo Session: Actively Search Oxides with Desired Electrochemical Stability**

Welcome to the **demo session** for the active exploration of oxides with desired electrochemical stability. To actively explore the materials space with artificial intelligence, we employ the technique of **Bayesian Optimization**. After selecting the **Acquisition strategy** and **Calculation method**, you can click the **next material** button, who initiates the acquisition of a new material through the **Acquisition Strategy**. Once a material is selected, the **Calculation Method** determines its target property. After acquiring the target property, the material is moved from the **Candidate Space** to the **Calculated Space** and is subsequently incorporated into the dataset to train and refine future SISSO models, thereby continuously enhancing the accuracy and efficiency of material discovery.

Please click the info buttons to explore the meaning of **Acquisition strategy** and **Calculation method**.

##### **Acquiring New Materials**

When you're ready, click the **Next Material** button to begin acquiring new materials. Repeat this process by clicking the **Next Material** button to continue the active learning cycle. You can see how the statistics and results change during the process, as well as the report of the SISSO Model.

##### **Processing Time:**

- **Random Acquisition:** Approximately **10 seconds** per material.
- **PI, EI, UCB, LCB Acquisition:** Approximately **2 minutes** per material.

##### **The End**

You can click the **Next Material** button as many times as you need until you have identified the desired material.

---
""",
example_path = Path(__file__).parent / "assets/example.tar.gz",
use_template_geometry=False,
acquisition_max=False,
MLI_range=[-0.1,10000],
plot_texts={
        "text1" : "## Histogram of Pourbaix Free Energy",
        "text2" : "## Min Observed Pourbaix Free Energy",
        "text3" : 'Min Discovered Pourbaix Free Energy',
},

)
