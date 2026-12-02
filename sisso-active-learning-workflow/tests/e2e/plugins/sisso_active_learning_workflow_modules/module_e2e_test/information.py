"""
A minimal plugin for the end-to-end tests of the app.

The example data in assets/example is synthetic: the target property is a linear
function of the two user provided features, 1.5 * x1 + 0.7 * x2 + 0.3, so a SISSO
model is found quickly. The property of a new material is never calculated with
FHI-aims here: the tests use the "Copy" calculation method only.
"""

import base64
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from sisso_active_learning_workflow.helper.helper_mongodb import (
    save_content_in_db,
    save_df_in_db,
)
from sisso_active_learning_workflow.helper.sisso_subpackages import SISSOSubPackage

TARGET_NAME = "test_property (eV)"
GOAL_THRESHOLD = 3.0

ASSETS = Path(__file__).parent / "assets"
TEMPLATE_GEOMETRY = (ASSETS / "example" / "template.geometry.in").read_text()


def make_dataset():
    """The calculated materials and the candidate materials of the example."""
    return (
        pd.read_csv(ASSETS / "example" / "existing_results.csv"),
        pd.read_csv(ASSETS / "example" / "candidate_space.csv"),
    )


def template_geometry_content():
    """The template geometry as it is sent by the upload component of the app."""
    encoded = base64.b64encode(TEMPLATE_GEOMETRY.encode("utf8")).decode("utf8")
    return "data:application/octet-stream;base64," + encoded


@dataclass
class SISSOSubPackage_thismodule(SISSOSubPackage):
    def auto_load_demo_example(self, session_id):
        df1, df2 = make_dataset()
        save_df_in_db(df1, "calculated_materials_0.csv", session_id)
        save_df_in_db(df2, "candidate_materials_0.csv", session_id)
        content3 = template_geometry_content()
        save_content_in_db(content3, "template.geometry.in", session_id)
        return df1, df2, content3, content3, "template.geometry.in"

    def update_active_learning_goal(self, list_goals, all_values, this_value):
        vnow = 1 if (this_value > GOAL_THRESHOLD) else 0
        return vnow if len(list_goals) == 0 else list_goals[-1] + vnow

    def query_new_material_submit_flow(
        self, atoms=None, formula=None, directory=None, session_id=None
    ):
        raise NotImplementedError("The test plugin does not run FHI-aims.")

    def query_new_material_output(
        self, flow=None, formula=None, directory=None, session_id=None
    ):
        raise NotImplementedError("The test plugin does not run FHI-aims.")


information = SISSOSubPackage_thismodule(
    name="E2E Test Property",
    demo_name="demo-session-e2e-test",
    target_name=TARGET_NAME,
    description="",
    input_demo_session_label="End-to-end test project.",
    description_md_1="* **End-to-end test project**",
    description_md_upload="e2e test: upload",
    description_md_featurizing="e2e test: featurizing",
    default_atomic_features_list=["atomic_ea"],
    default_preload_user_provided_features_list=["x1", "x2"],
    description_md_model_training="e2e test: model training",
    description_md_active_learning="e2e test: active learning",
    example_path=ASSETS / "example.tar.gz",
    use_template_geometry=True,
    acquisition_max=True,
    MLI_range=[GOAL_THRESHOLD, 100.0],
    plot_texts={
        "text1": "## Histogram of Test Property",
        "text2": "## Max Observed Test Property",
        "text3": "Number of Materials with Target Test Property",
    },
)
