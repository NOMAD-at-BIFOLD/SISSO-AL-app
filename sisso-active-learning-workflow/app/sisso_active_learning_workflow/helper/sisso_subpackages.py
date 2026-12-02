# ------------------------------------------------------------
# Subpackage Base Class and File Encoding/Decoding Utilities
# ------------------------------------------------------------

from dataclasses import dataclass
from typing import Optional
from pathlib import Path
import base64
import os

from sisso_active_learning_workflow.helper.helper_sessions import get_upload_directory

@dataclass
class SISSOSubPackage:
    """
    Data class representing metadata and interface for a SISSO plugin subpackage.

    This class is meant to be extended or instantiated with plugin-specific data
    and optionally overridden with custom logic for:
        - loading demo data
        - defining active learning goals
        - submitting new structure flows
        - handling outputs
    """

    name: str
    demo_name: str
    target_name: str
    description: str
    input_demo_session_label: str
    description_md_1: str
    description_md_upload: str
    description_md_featurizing: str
    default_atomic_features_list: list
    default_preload_user_provided_features_list: list
    description_md_model_training: str
    description_md_active_learning: str
    example_path: Path
    use_template_geometry: bool
    acquisition_max: bool
    MLI_range: list
    plot_texts: dict
    # optional: the largest uncertainty of a prediction (in the units of the target
    # property) for a candidate to be considered by the acquisition strategies;
    # by default it is set from the spread of the target property of the calculated materials
    max_uncertainty: Optional[float] = None
    #demo_session_prefix: str
    #input_target_property_label: str
    #input_target_property_value: str
    #target_property: str

    # hold the place for actual implementation to automaticly load the demo example.
    def auto_load_demo_example(self, session_id):
        return None
    
    def update_active_learning_goal(self, list_goals, all_values, this_value):
        return None
    
    def query_new_material_submit_flow(self, atoms = None, formula = None, directory=None, session_id=None):
        return None

    def query_new_material_output(self, flow = None, formula = None, directory=None, session_id=None):
        return None

def save_file(content, name, session_id):
    """
    Decode a base64-encoded uploaded file and save it to a session-specific directory.

    Parameters:
        content (str or bytes): Base64 string from a Dash file upload component.
        name (str): Filename to save as.
        session_id (str): Unique session identifier to isolate files per user/session.
    """

    if isinstance(content, str):
        content = content.encode("utf8")
    data = content.split(b";base64,")[1]
    UPLOAD_DIRECTORY = get_upload_directory(session_id)
    with open(os.path.join(UPLOAD_DIRECTORY, name), "wb") as fp:
        fp.write(base64.decodebytes(data))

def encode_file_to_base64(file_path):
    """
    Encode a file into a base64 string.

    Parameters:
        file_path (str): Path to the file to encode.

    Returns:
        str: Base64-encoded string suitable for embedding in HTML or Dash.
    """

    with open(file_path, "rb") as file:
        file_content = file.read()
        encoded_content = base64.b64encode(file_content)
        return encoded_content.decode('utf-8')