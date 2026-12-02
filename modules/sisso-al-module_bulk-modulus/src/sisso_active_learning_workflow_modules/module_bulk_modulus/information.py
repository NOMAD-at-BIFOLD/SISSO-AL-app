"""
information.py

This module defines a plugin subpackage for the SISSO-based active learning web application,
specifically tailored to the discovery of materials with high bulk modulus.

Key components:
- Defines `SISSOSubPackage_thismodule`, a subclass of `SISSOSubPackage`, which encapsulates
  all plugin-specific APIs and logic.
- Provides functions for calculating the bulk modulus of materials using FHI-aims via Atomate2,
  submitted with jobflow-remote.
- Implements data loading for demonstration purposes and defines criteria for active learning decisions.
- Contains rich metadata used by the frontend UI during featurizing, model training, and active learning stages.

This file integrates simulation workflows, remote job submission, database interaction,
and UI-related descriptions in a structured format compatible with the SISSO app architecture.
"""

import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from atomate2.aims.flows.eos import AimsEosMaker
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
    "species_dir": "lightdense",
    "k_grid": [7, 7, 7],
    "rlsy_symmetry": "all",
}

# generate flow
eos_relax_maker = RelaxMaker.fixed_cell_relaxation(
    user_params=parameters, method="ltrm"
)

initial_relax_maker = RelaxMaker.full_relaxation(user_params=parameters, method="ltrm")


def get_bulk_modulus_via_atomate2_aims_eos_remote_submit(atoms):
    pmg_structure = AseAtomsAdaptor.get_structure(atoms)
    flow = AimsEosMaker(
        initial_relax_maker=initial_relax_maker,
        eos_relax_maker=eos_relax_maker,
        number_of_frames=4,
        linear_strain=[-0.02, 0.02],
    ).make(pmg_structure)

    # submit to the jobflow-remote project of the app; the resources of the jobs
    # are taken from the configuration of the worker
    j_id = submit_flow(flow, project=SETTINGS.JOBFLOW_PROJECT)

    # save flow db ids into the database
    save_j_id(j_id)

    return flow


def get_bulk_modulus_via_atomate2_aims_eos_remote_output(flow):
    js = get_jobstore()
    js.connect()

    output = None
    while output is None:
        try:
            output = js.get_output(flow.jobs[-1].uuid)
        except Exception:
            time.sleep(10)

    # Run the flow or job and ensure that it finished running successfully
    return output["relax"]["EOS"]["birch_murnaghan"]["b0"]  # bulk modulus in eV/A^3


### define the general functions called by the main workflow app


@dataclass
class SISSOSubPackage_thismodule(SISSOSubPackage):
    def auto_load_demo_example(self, session_id):
        df1 = pd.read_csv(Path(__file__).parent / "assets/example/existing_results.csv")
        save_df_in_db(df1, "calculated_materials_0.csv", session_id)
        df2 = pd.read_csv(Path(__file__).parent / "assets/example/candidate_space.csv")
        save_df_in_db(df2, "candidate_materials_0.csv", session_id)
        content3 = "data:application/octet-stream;base64," + encode_file_to_base64(
            Path(__file__).parent / "assets/example/template.geometry.in"
        )
        save_file(content3, "template.geometry.in", session_id)
        save_content_in_db(content3, "template.geometry.in", session_id)
        data3 = content3
        name3 = "template.geometry.in"
        return df1, df2, content3, data3, name3

    def update_active_learning_goal(self, list_goals, all_values, this_value):
        vnow = 1 if (this_value > 1.35) else 0
        return vnow if len(list_goals) == 0 else list_goals[-1] + vnow

    def query_new_material_submit_flow(
        self, atoms=None, formula=None, directory=None, session_id=None
    ):
        flow = get_bulk_modulus_via_atomate2_aims_eos_remote_submit(atoms)
        return flow

    def query_new_material_output(
        self, flow=None, formula=None, directory=None, session_id=None
    ):
        ret = get_bulk_modulus_via_atomate2_aims_eos_remote_output(flow)
        return ret


### define the extra information for this subpackage

information = SISSOSubPackage_thismodule(
    name="Bulk Modulus",
    demo_name="demo-session-bulk-modulus",
    target_name="bulk_modulus_ABO3 (eV/AA^3)",
    description="",
    input_demo_session_label="Actively Search Perovskites with Large Bulk Modulus.",
    description_md_1="* **Actively Search Perovskites with Large Bulk Modulus:** Leverage Artificial Intelligence-guided active search to identify perovskites with exceptionally large bulk moduli.",
    description_md_upload="""
##### **Demo Session: Exploring High Bulk Modulus Perovskites**
Welcome to the **demo session** for the active exploration of high bulk modulus perovskites.
* Data Uploaded: We have preloaded all necessary data for your convenience.
* Download Example: Click the Download Example button below to obtain sample files and review the data structure.

Click the **Next** button at the bottom to proceed.

---
""",
    description_md_featurizing="""
##### **Demo Session: Exploring High Bulk Modulus Perovskites**
Welcome to the **demo session** for the active exploration of high bulk modulus perovskites. The artificial intelligence method we utilize in this app is SISSO. Please click the info button next to **SISSO** to learn more about SISSO.

The first step in using SISSO is to select the primary features. In this app, you can choose features from **User Provided Features** and/or **Predefined Atomic Features**.

In this demo, we have pre-selected several features for you. Scroll down to the bottom and click the **Select Features and Continue** button to proceed.

---

""",
    default_atomic_features_list=[],
    default_preload_user_provided_features_list=[
        "r_sA",
        "r_sB",
        "r_valA",
        "r_valB",
        "ZA",
        "ZB",
        "A_atomic_stiffness",
        "B_atomic_stiffness",
    ],
    description_md_model_training="""
##### **Demo Session: Exploring High Bulk Modulus Perovskites**

Welcome to the **demo session** for the active exploration of high bulk modulus perovskites. On this page, we will train a **SISSO** model using your dataset.

##### **Selected Primary Features**

Under **Selected Primary Features**, the primary features chosen from the **Featurizing** page are listed for your review. 

##### **SISSO Parameters**

Similar to other AI methods, SISSO has input parameters that control the training process and model complexity. We have preselected reasonable defaults, and you can review them by clicking the **Show SISSO Parameters** button.

##### **Model Training**

1. **Initiate Training:**
   - Click the **Model Training** button to start training the SISSO model.
   
2. **Processing Time:**
   - Wait for approximately 10 seconds while the code generates the SISSO model and a comprehensive report.
   
3. **Understanding the Model:**
   - The resulting SISSO model is a **two-dimensional** model. These two dimensions represent primary features combined through mathematical operators, making the model **explainable** and easy to interpret.

4. **Additional Results**

   - A **correlation plot** and a **materials property map** are also provided in the results. These visualizations help you understand the relationships between features and properties, and explore the distribution of materials within the property space.


After reviewing the report, please click the **Next** button to proceed to the active learning stage.

---
""",
    description_md_active_learning="""
##### **Demo Session: Exploring High Bulk Modulus Perovskites**

Welcome to the **demo session** for the active exploration of high bulk modulus perovskites. To actively explore the materials space with artificial intelligence, we employ **bayesian optimization**. After selecting the **Acquisition strategy** and **Calculation method**, you can click the **next material** button, which initiates the acquisition of a new material through the **Acquisition strategy**. Once a material is selected, the **Calculation method** determines its target property. After acquiring the target property, the material is moved from the **Candidate Materials** to the **Calculated Materials** and is subsequently incorporated into the dataset to train and refine future SISSO models, thereby continuously enhancing the accuracy and efficiency of material discovery.

Please click the info buttons to explore the meaning of **Acquisition strategy** and **Calculation method**.

##### **Acquiring New Materials**

When you're ready, click the **next material** button to begin acquiring new materials. Repeat this process by clicking the **next material** button to continue the active learning cycle. You can see how the statistics and results change during the process, as well as the report of the SISSO Model.

##### **The End**

You can click the **next material** button as many times as you want until you have identified the desired material or the pool of **Candidate Materials** is exhausted.

---
""",
    example_path=Path(__file__).parent / "assets/example.tar.gz",
    use_template_geometry=True,
    acquisition_max=True,
    MLI_range=[1.35, 10000],
    plot_texts={
        "text1": "## Histogram of Bulk Modulus",
        "text2": "## Active Learning Success Rate",
        "text3": "New Materials with Target Bulk Modulus (> 1.35 eV/AA^3)",
    },
)
