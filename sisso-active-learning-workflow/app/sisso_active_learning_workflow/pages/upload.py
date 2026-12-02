import dash
from dash import dcc, html, callback, Output, Input, State, callback_context, no_update
import dash_bootstrap_components as dbc
import os
import base64
import io
import pandas as pd
from sisso_active_learning_workflow.helper.helper_mongodb import (
    save_df_in_db,
    save_content_in_db,
    load_df_from_db,
    load_content_from_db,
    save_large_content_in_db,
)
from sisso_active_learning_workflow.helper.sisso_subpackages import save_file
from sisso_active_learning_workflow.helper.helper_sessions import get_upload_directory
from collections import defaultdict
from ase.db import connect
from sisso_active_learning_workflow.helper.helper_sisso_subpackages import (
    list_subpackages,
    get_subpackage_information,
)


dash.register_page(
    __name__,
    order=10,  # position of the page in the navigation
    path="/upload",  # '/' is home page and it represents the url
    name="Upload",  # name of page, commonly used as name of link
    title="Index",  # title that appears on browser's tab
    description="Histograms are the new bar charts.",
)


# Parse template geometry file to count each type of atom.
def atoms_counts_from_template(lines_template):
    atoms_counts = defaultdict(int)
    for line in lines_template:
        words = line.split()
        if words[0] == "atom" or words[0] == "atom_frac":
            key = words[-1]
            atoms_counts[key] += 1
    return atoms_counts


# Layout of the Upload page
layout = html.Div(
    [
        html.Div(id="session_id_output", style={"whiteSpace": "pre-line"}),
        dcc.ConfirmDialog(
            id="confirm-pg10",
            message="Please provide a session id in home page!",
        ),
        dbc.Popover(
            dbc.PopoverBody(
                dcc.Markdown(
                    """
##### **File Upload Requirements**

You need to upload **three files**. Please ensure each file meets the specified criteria outlined below:

1. **Calculated Results File**
   
   - **Format:** CSV
   - **Contents:**
     - **Material Column:** A column named `material` containing the names of the materials.
     - **Template Atom Columns:** Columns corresponding to each **Template Atom** as defined in the `geometry.in` file, containing the chemical symbols of the elements.
     - **Target Property Column:** A column for the target property, named exactly as the target property of the project including the unit, e.g. `bulk_modulus (eV/AA^3)`.
     - **(Optional) Features Columns:** Columns corresponding to each feature provided by user. Features can also be added by this app in the Featurizing page.

2. **Candidate Materials File**
   
   - **Format:** CSV
   - **Contents:**
     - **Material Column:** A column named `material` containing the names of the candidate materials.
     - **Template Atom Columns:** Columns identical to those in the Calculated Results File.
     - **(Optional) Features Columns:** Columns corresponding to each feature provided by user. Features can also be added by this app in the Featurizing page.
   - **Notes:**
     - **Without Target Property:** If the target property is not calculated, it can be computed using **FHI-aims** calculations.
     - **Testing AI Features:** If you wish to test the artificial intelligence features, you can include the target property column. We will automatically copy the already calculated information for you.
     - Materials that are also in the Calculated Results File are removed from the candidates.

3. **Providing Geometries for Materials**

   To provide geometries for each material, we provide two main approaches:

    - **Search for materials with the same template structure**
       - Provide a **template file** containing the structure of interest.
    
    - **Search for materials with different structures**
       - Provide material structures in the **ASE database format** for flexibility in diverse structures.

    3.1 
       - **Format:** FHI-aims `geometry.in`; the name of the file has to end with `geometry.in`
       - **Contents:**
         - Follows the same structure as the standard `geometry.in` file.
         - **Template Atoms:** Some atoms are labeled as **template atoms** within square brackets (e.g., `[TemplateAtom]`).

    3.2
       - **Format:** ASE database file with the `.db` extension
       - **Contents:**
         - The structures of the materials; they are found by the `formula` column of the spreadsheets.
         - We refer users to the ASE database user guide for further details.

---

##### **Get Started**

You can download the example files to try out the upload process and familiarize yourself with the required file formats.
"""
                )
            ),
            target="helper-pg10",
            trigger="click",
        ),
        dcc.Download(id="download-example"),
        dbc.Container(
            [
                dbc.Row(
                    dcc.Markdown(id="output-header-pg10"),
                ),
                dbc.Row(
                    dbc.InputGroup(
                        [
                            dbc.Button(
                                "download example",
                                n_clicks=0,
                                id="download-example-button",
                            ),
                            dbc.Button(
                                id="helper-pg10",
                                className="bi bi-info-circle py-0 px-1",
                            ),
                        ]
                    ),
                ),
                dbc.Row(
                    dcc.Upload(
                        id="upload-data",
                        children=html.Div(
                            [
                                "Existing results spreadsheet file",
                            ]
                        ),
                        style={
                            "width": "100%",
                            "height": "60px",
                            "lineHeight": "60px",
                            "borderWidth": "1px",
                            "borderStyle": "dashed",
                            "borderRadius": "5px",
                            "textAlign": "center",
                            "margin": "10px",
                        },
                        multiple=False,
                    ),
                ),
                dbc.Row(
                    dcc.Upload(
                        id="upload-data-2",
                        children=html.Div(
                            [
                                "Candidate space spreadsheet file",
                            ]
                        ),
                        style={
                            "width": "100%",
                            "height": "60px",
                            "lineHeight": "60px",
                            "borderWidth": "1px",
                            "borderStyle": "dashed",
                            "borderRadius": "5px",
                            "textAlign": "center",
                            "margin": "10px",
                        },
                        multiple=False,
                    ),
                ),
                dbc.Row(
                    dbc.Col(
                        dcc.Upload(
                            id="upload-data-3",
                            children=html.Div(
                                ["Structural template or structural database file"]
                            ),
                            style={
                                "width": "100%",
                                "height": "60px",
                                "lineHeight": "60px",
                                "borderWidth": "1px",
                                "borderStyle": "dashed",
                                "borderRadius": "5px",
                                "textAlign": "center",
                                "margin": "10px",
                            },
                            multiple=False,
                        ),
                    ),
                ),
                dbc.Row(
                    html.Div(
                        id="textarea-pg10-output", style={"whiteSpace": "pre-line"}
                    ),
                ),
                dbc.Row(
                    dbc.Col(
                        dbc.Button(
                            "Next",
                            n_clicks=0,
                            id="next-button",
                            disabled=True,
                            href=dash.get_relative_path("/featurizing"),
                        ),
                        width="auto",
                    )
                ),
            ]
        ),
    ]
)


# Callback for processing uploaded files and updating workflow state
@callback(
    Output("textarea-pg10-output", "children"),
    Output("store_session_id", "data"),
    Output("upload-data", "disabled"),
    Output("upload-data-2", "disabled"),
    Output("upload-data-3", "disabled"),
    Output("next-button", "disabled"),
    Input("upload-data", "contents"),
    State("upload-data", "filename"),
    State("upload-data", "last_modified"),
    Input("upload-data-2", "contents"),
    State("upload-data-2", "filename"),
    State("upload-data-2", "last_modified"),
    Input("upload-data-3", "contents"),
    State("upload-data-3", "filename"),
    State("upload-data-3", "last_modified"),
    State("store_session_id", "data"),
)
def update_output(
    content, name, date, content2, name2, date2, content3, name3, data3, data_session_id
):
    session_id = data_session_id["session_id"]
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    df1 = load_df_from_db("calculated_materials_0.csv", session_id)
    df2 = load_df_from_db("candidate_materials_0.csv", session_id)
    data3 = load_content_from_db("template.geometry.in", session_id)
    disable_upload = False
    disabled_next_button = True
    if df1 is None:
        output1 = "calculated materials spreadsheet not yet uploaded"
    if df2 is None:
        output2 = "candidate materials spreadsheet not yet uploaded"
    if data3 is None:
        output3 = "template geometry file not yet uploaded"
    if workflow_state["state"] == "uploading":
        if callback_context.triggered_id == "upload-data":
            if content is not None:
                save_file(content, "calculated_materials_0.csv", session_id)
                UPLOAD_DIRECTORY = get_upload_directory(session_id)
                df1 = pd.read_csv(
                    os.path.join(UPLOAD_DIRECTORY, "calculated_materials_0.csv")
                )
                save_df_in_db(df1, "calculated_materials_0.csv", session_id)
        elif callback_context.triggered_id == "upload-data-2":
            if content2 is not None:
                save_file(content2, "candidate_materials_0.csv", session_id)
                UPLOAD_DIRECTORY = get_upload_directory(session_id)
                df2 = pd.read_csv(
                    os.path.join(UPLOAD_DIRECTORY, "candidate_materials_0.csv")
                )
                save_df_in_db(df2, "candidate_materials_0.csv", session_id)
        elif callback_context.triggered_id == "upload-data-3":
            if content3 is not None:
                if name3.endswith("geometry.in"):
                    save_file(content3, "template.geometry.in", session_id)
                    save_content_in_db(content3, "template.geometry.in", session_id)
                    data3 = content3
                if name3.endswith(".db"):
                    save_file(content3, "structural_database.db", session_id)
                    save_large_content_in_db(
                        content3, "structural_database.db", session_id
                    )
                    data3 = content3
    demo_name_in_session_id = session_id[:-37]
    demo_names = [
        get_subpackage_information(subpackage).demo_name
        for subpackage in list_subpackages
    ]
    funcs = [
        get_subpackage_information(subpackage).auto_load_demo_example
        for subpackage in list_subpackages
    ]
    dict_demo_name_func = dict(zip(demo_names, funcs))
    if demo_name_in_session_id in dict_demo_name_func:
        df1, df2, content3, data3, name3 = dict_demo_name_func[demo_name_in_session_id](
            session_id
        )
        disable_upload = True
    n_upload = 0
    if df1 is not None:
        output1 = f"We found {len(df1.index)} materials in the calculated materials spreadsheet"
        n_upload += 1
    if df2 is not None:
        output2 = f"We found {len(df2.index)} materials in the candidate materials spreadsheet"
        n_upload += 1
    if data3 is not None:
        if name3.endswith("geometry.in"):
            n_upload += 1
            buf = io.StringIO(
                base64.decodebytes(
                    load_content_from_db("template.geometry.in", session_id)
                    .encode("utf8")
                    .split(b";base64,")[1]
                ).decode("utf8")
            )
            lines_template = buf.readlines()

            atoms_counts = atoms_counts_from_template(lines_template)
            output3 = "We found template geometry.in with the formula "
            for atom, count in atoms_counts.items():
                output3 += atom
                if count != 1:
                    output3 += str(count)
        if name3.endswith(".db"):
            n_upload += 1
            UPLOAD_DIRECTORY = get_upload_directory(session_id)
            db = connect(os.path.join(UPLOAD_DIRECTORY, "structural_database.db"))
            output3 = f"We found structural database with {db.count()} materials in it."
    output4 = ""
    if n_upload == 3:
        workflow_state["upload_finish"] = True
        save_content_in_db(workflow_state, "workflow_state.json", session_id)
        df_calculated = load_df_from_db("calculated_materials_0.csv", session_id)
        df_candidate = load_df_from_db("candidate_materials_0.csv", session_id)
        set_calculated = set(df_calculated.material)
        set_candidate = set(df_candidate.material)
        set_candidate = set_candidate - set_calculated
        df_candidate = df_candidate[df_candidate["material"].isin(set_candidate)]
        df_candidate = df_candidate.reset_index(drop=True)
        save_df_in_db(df_candidate, "candidate_materials_0.csv", session_id)
        output4 = "You have uploaded all the necessary information. To proceed, please click the Next button."
        disabled_next_button = False
    if workflow_state["state"] != "uploading":
        output4 = "The active learning workflow has passed the uploading stage. \nIf you would like to work on another dataset, please use another session id."
        disable_upload = True
    return (
        output1 + "\n" + output2 + "\n" + output3 + "\n" + output4,
        data_session_id | workflow_state,
        disable_upload,
        disable_upload,
        disable_upload,
        disabled_next_button,
    )


# Callback for updating the markdown header based on the session id
@callback(
    Output("output-header-pg10", "children"),
    Input("store_session_id", "data"),
)
def update_session_id(data):
    if data is None:
        return no_update
    session_id = data["session_id"]
    demo_name_in_session_id = session_id[:-37]
    demo_names = [
        get_subpackage_information(subpackage).demo_name
        for subpackage in list_subpackages
    ]
    descriptions = [
        get_subpackage_information(subpackage).description_md_upload
        for subpackage in list_subpackages
    ]
    dict_demo_name_description = dict(zip(demo_names, descriptions))
    if demo_name_in_session_id in dict_demo_name_description:
        return dict_demo_name_description[demo_name_in_session_id]

    return no_update


# Callback to send the example file for download
@callback(
    Output("download-example", "data"),
    Input("download-example-button", "n_clicks"),
    State("store_session_id", "data"),
    prevent_initial_call=True,
)
def func(n_clicks, data_session_id):
    session_id = data_session_id["session_id"]
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    target_property = workflow_state["target_property"]
    target_names = [
        get_subpackage_information(subpackage).target_name
        for subpackage in list_subpackages
    ]
    example_files = [
        get_subpackage_information(subpackage).example_path
        for subpackage in list_subpackages
    ]
    dict_target_property_example_file = dict(zip(target_names, example_files))
    return dcc.send_file(dict_target_property_example_file[target_property])
