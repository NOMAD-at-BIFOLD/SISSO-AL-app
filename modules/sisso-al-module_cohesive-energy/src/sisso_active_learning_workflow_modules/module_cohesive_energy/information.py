"""
information.py

The plugin of the SISSO active learning web application for the discovery of perovskites
with a large cohesive energy. The energy is calculated with FHI-aims, with the relaxation
workflow of atomate2 submitted with jobflow-remote.
"""

import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from atomate2.aims.jobs.core import RelaxMaker
from jobflow_remote import submit_flow
from pymatgen.io.ase import AseAtomsAdaptor

from sisso_active_learning_workflow.helper import SETTINGS
from sisso_active_learning_workflow.helper.helper_jobflow import get_jobstore
from sisso_active_learning_workflow.helper.helper_mongodb import (
    save_content_in_db,
    save_df_in_db,
    save_j_id,
)
from sisso_active_learning_workflow.helper.sisso_subpackages import (
    SISSOSubPackage,
    encode_file_to_base64,
    save_file,
)

## helper functions and parameters for the aims workflow

# "species_dir" is the name of the folder with the species defaults inside of the folder
# given in the AIMS_SPECIES_DIR setting of pymatgen
parameters = {
    "species_dir": "light",
    "k_grid": [7, 7, 7],
    "rlsy_symmetry": "all",
}


def submit_cohesive_energy_flow(atoms):
    pmg_structure = AseAtomsAdaptor.get_structure(atoms)
    flow = RelaxMaker.full_relaxation(
        user_params=parameters, method="ltrm"
    ).make(pmg_structure)

    # submit to the jobflow-remote project of the app
    j_id = submit_flow(flow, project=SETTINGS.JOBFLOW_PROJECT)

    # save flow db ids into the database
    save_j_id(j_id)
    return flow


def get_flow_output(flow):
    js = get_jobstore()
    js.connect()

    output = None
    while output is None:
        try:
            output = js.get_output(flow.jobs[-1].uuid)
        except Exception:
            time.sleep(10)

    return output["energy"]

### define the general functions called by the main workflow app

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
        content3 = "data:application/octet-stream;base64," \
          + encode_file_to_base64(Path(__file__).parent / "assets/example/template.geometry.in")
        save_file(content3, "template.geometry.in", session_id)
        save_content_in_db(content3, "template.geometry.in", session_id)
        data3 = content3
        name3 = "template.geometry.in"
        return df1, df2, content3, data3, name3

    def update_active_learning_goal(self, list_goals, all_values, this_value):
        vnow = 1 if (this_value > 8) else 0
        return vnow if len(list_goals) == 0 else list_goals[-1]+vnow

    def query_new_material_submit_flow(self, atoms=None, formula=None, directory=None, session_id=None):
        flow = submit_cohesive_energy_flow(atoms)
        return flow
    
    def query_new_material_output(self, flow=None, formula = None, directory=None, session_id=None):
        ret = get_flow_output(flow)
        return ret


### define the extra information for this subpackage
information = SISSOSubPackage_thismodule(
    name = "Cohesive Energy",
    demo_name = "demo-session-cohesive-energy",
    target_name = "cohesive_energy (eV/atom)",
    description = "",
    input_demo_session_label = "Actively Search Perovskites with Large Cohesive Energy.",
    description_md_1 = "* **Actively Search Perovskites with Large Cohesive Energy:** "
                       "Leverage Artificial Intelligence-guided active search to identify "
                       "perovskites with exceptionally large cohesive energy.",
    description_md_upload = """
##### **Demo Session: Exploring Perovskites with High Cohesive Energy**
Welcome to the **demo session** for the active exploration of high cohesive energy perovskites.
* Data Uploaded: We have preloaded all necessary data for your convenience.
* Download Example: Click the Download Example button below to obtain sample files and review the data structure.

Click the **Next** button at the bottom to proceed.

---
""",
    description_md_featurizing = """
##### **Demo Session: Exploring Perovskites with High Cohesive Energy**
Welcome to the **demo session** for the active exploration of high cohesive energy perovskites. 
The artificial intelligence method we utilize in this app is SISSO. Please click the info button 
next to **SISSO** to learn more about SISSO.

The first step in using SISSO is to select the primary features. In this app, you can choose features from 
**User Provided Features** and/or **Predefined Atomic Features**.

In this demo, we have pre-selected several features for you. Scroll down to the bottom and click the 
**Select Features and Continue** button to proceed.

---

""",
    default_atomic_features_list = [
        "atomic_ea",
        "atomic_ip",
    ],
    default_preload_user_provided_features_list = [],
    description_md_model_training = """
##### **Demo Session: Exploring Perovskites with High Cohesive Energy**

Welcome to the **demo session** for the active exploration of high cohesive energy perovskites. 
On this page, we will train a **SISSO** model using your dataset.

##### **Selected Primary Features**

Under **Selected Primary Features**, the primary features chosen from the **Featurizing** page 
are listed for your review. 

##### **SISSO Parameters**

Similar to other AI methods, SISSO has input parameters that control the training process and model complexity. 
We have preselected these parameters for you, and you can review them by clicking the **Show SISSO Parameters** button.

##### **Model Training**

1. **Initiate Training:**
   - Click the **Model Training** button to start training the SISSO model.
   
2. **Processing Time:**
   - Wait for approximately **10 seconds** while the code generates the SISSO model and a comprehensive report.
   
3. **Understanding the Model:**
   - The resulting SISSO model is a **two-dimensional** model. These two dimensions represent primary features
    combined through mathematical operators, making the model **explainable** and easy to interpret.

4. **Additional Results**

   - A **correlation plot** and a **materials property map** are also provided in the results. 
   These visualizations help you understand the relationships between features and properties, 
   and explore the distribution of materials within the property space.


After review the report, please click the **Next** button to proceed. 

---
""",
description_md_active_learning= """
##### **Demo Session: Exploring Perovskites with High Cohesive Energy**

Welcome to the **demo session** for the active exploration of high cohesive energy perovskites. 
To actively explore the materials space with artificial intelligence, we employ the technique of 
**Bayesian Optimization**. After selecting the **Acquisition strategy** and **Calculation method**, 
you can click the **next material** button, who initiates the acquisition of a new material through the 
**Acquisition Strategy**. Once a material is selected, the **Calculation Method** determines its target property.
 After acquiring the target property, the material is moved from the **Candidate Space** to the **Calculated Space** 
 and is subsequently incorporated into the dataset to train and refine future SISSO models, thereby continuously 
 enhancing the accuracy and efficiency of material discovery.

Please click the info buttons to explore the meaning of **Acquisition strategy** and **Calculation method**.

##### **Acquiring New Materials**

When you're ready, click the **Next Material** button to begin acquiring new materials. Repeat this process by 
clicking the **Next Material** button to continue the active learning cycle. You can see how the statistics and 
results change during the process, as well as the report of the SISSO Model.

##### **Processing Time:**

- **Random Acquisition:** Approximately **10 seconds** per material.
- **PI, EI, UCB, LCB Acquisition:** Approximately **2 minutes** per material.

##### **The End**

You can click the **Next Material** button as many times as you need until you have identified the desired material.

---
""",
example_path = Path(__file__).parent / "assets/example.tar.gz",
use_template_geometry=True,
acquisition_max=True,
MLI_range=[8,10000],
plot_texts={
        "text1" : "## Histogram of Cohesive Energy",
        "text2" : "## Max Observed Cohesive Energy",
        "text3" : 'Number of Materials with Target Cohesive Energy',
},
)