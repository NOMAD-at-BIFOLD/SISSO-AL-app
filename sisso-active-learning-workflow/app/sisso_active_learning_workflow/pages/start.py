import dash
from dash import dcc, html, callback, Output, Input, callback_context, no_update
import dash_bootstrap_components as dbc
import os
from pathlib import Path
from sisso_active_learning_workflow.helper.helper_mongodb import (
    save_content_in_db,
    load_content_from_db,
)
from sisso_active_learning_workflow.helper.helper_sessions import (
    SESSION_ID_RULES,
    get_upload_directory,
    is_valid_session_id,
)
import uuid
from sisso_active_learning_workflow.helper.helper_sisso_subpackages import (
    list_subpackages,
    get_subpackage_information,
)

# ---------------------------------------------
# Register this page in the Dash multipage app
# ---------------------------------------------
# To create meta tag for each page, define the title, image, and description.
dash.register_page(
    __name__,
    order=5,  # position of the page in the navigation
    path="/start",  # '/' is home page and it represents the url
    name="Start",  # name of page, commonly used as name of link
    title="Start",  # title that appears on browser's tab
    description="The start page of sisso workflow",
)

homedir = Path(__file__).parent.parent

# ---------------------------------------------
# Define page layout: instructions, forms, and controls
# ---------------------------------------------

layout = html.Div(
    [
        dcc.Location(id="url-pg05", refresh="callback-nav"),
        dbc.Container(
            [
                dbc.Row(
                    dbc.Col(
                        dcc.Markdown(
                            f"""
### **Getting Started**

Artificial intelligence begins with defining a **target property**. By loading a **Demo Project**, predefined target properties are automatically loaded, and the app guides you through the entire workflow.

""",
                            style={"marginTop": 10, "marginBottom": 0},
                        ),
                        width={"size": 12},
                    )
                ),
                dbc.Row(
                    dbc.Col(
                        dcc.Markdown(
                            f"""Note that calculating the target property of new materials with FHI-aims on the fly requires FHI-aims and a jobflow-remote project to be set up for the app, see the [documentation](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/usage/fhi-aims/). Without them, the precalculated data of the projects can be used. If you need help with the FHI-aims calculations, please contact us by clicking the **Contact Us** button on the left.""",
                            style={"marginTop": 10, "marginBottom": 0},
                        ),
                        width={"size": 12},
                    )
                ),
                dbc.Row(
                    dbc.Col(
                        dcc.Markdown(
                            f""" The simplest way to explore the app is to load a demo project.""",
                            style={"marginTop": 10, "marginBottom": 0},
                        ),
                        width={"size": 12},
                    )
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dbc.InputGroup(
                                    [
                                        dbc.Select(
                                            id="input_demo_session",
                                            options=[
                                                {
                                                    "label": get_subpackage_information(
                                                        subpackage
                                                    ).input_demo_session_label,
                                                    "value": get_subpackage_information(
                                                        subpackage
                                                    ).demo_name,
                                                }
                                                for subpackage in list_subpackages
                                            ],
                                            placeholder="Demo Project",
                                        ),
                                        dbc.Button(
                                            "Load Demo Project",
                                            id="load_demo_session_button",
                                            n_clicks=0,
                                            disabled=True,
                                        ),
                                        dbc.Button(
                                            id="helper-pg05-2",
                                            className="bi bi-info-circle py-0 px-1",
                                        ),
                                    ]
                                ),
                            ],
                            width={"size": 12},
                        ),
                    ]
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dcc.Markdown(
                                    id="textarea-pg05-output_0",
                                    style={"whiteSpace": "pre-line"},
                                ),
                            ],
                            width={"size": 12},
                        ),
                    ]
                ),
                dbc.Row(
                    dbc.Col(
                        dcc.Markdown(
                            f"""
Alternatively, you can select a target property and enter a project name to start a new project.
""",
                            style={"marginTop": 10, "marginBottom": 0},
                        ),
                        width={"size": 12},
                    )
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dbc.InputGroup(
                                    [
                                        dbc.Select(
                                            id="input_subpackage_name",
                                            options=[
                                                {
                                                    "label": get_subpackage_information(
                                                        subpackage
                                                    ).name,
                                                    "value": get_subpackage_information(
                                                        subpackage
                                                    ).name,
                                                }
                                                for subpackage in list_subpackages
                                            ],
                                            placeholder="Type of Project",
                                        ),
                                        dbc.Input(
                                            id="input_session_id",
                                            type="text",
                                            placeholder="Project Name",
                                        ),
                                        dbc.Button(
                                            "New Project",
                                            id="new_session_button",
                                            n_clicks=0,
                                            disabled=True,
                                        ),
                                        dbc.Button(
                                            id="helper-pg05",
                                            className="bi bi-info-circle py-0 px-1",
                                        ),
                                    ]
                                ),
                            ],
                            width={"size": 12},
                        ),
                    ]
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dcc.Markdown(
                                    id="textarea-pg05-output_1",
                                    style={"whiteSpace": "pre-line"},
                                ),
                            ],
                            width={"size": 12},
                        ),
                    ]
                ),
                dbc.Row(
                    dbc.Col(
                        dcc.Markdown(
                            f""" Enter the project name to retrieve an ongoing project.
""",
                            style={"marginTop": 10, "marginBottom": 0},
                        ),
                        width={"size": 12},
                    )
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dbc.InputGroup(
                                    [
                                        dbc.Input(
                                            id="input_session_id_2",
                                            type="text",
                                            placeholder="Project Name",
                                        ),
                                        dbc.Button(
                                            "Load Project",
                                            id="load_session_button",
                                            n_clicks=0,
                                            disabled=True,
                                        ),
                                        dbc.Button(
                                            id="helper-pg05",
                                            className="bi bi-info-circle py-0 px-1",
                                        ),
                                    ]
                                ),
                            ],
                            width={"size": 12},
                        ),
                    ]
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dcc.Markdown(
                                    id="textarea-pg05-output_2",
                                    style={"whiteSpace": "pre-line"},
                                ),
                            ],
                            width={"size": 12},
                        ),
                    ]
                ),
            ]
        ),
        dbc.Popover(
            dbc.PopoverBody(
                dcc.Markdown(
                    f"""##### **Project Name**
Your project name acts as a unique identifier for your work and serves two main purposes:
* **Storage:** All results will be securely saved in the database under this name.
* **Retrieval:** Use this project name to access and continue your ongoing session seamlessly.

**Get Started:** Click the Load Demo Project button below to experience how it works.
"""
                ),
            ),
            target="helper-pg05",
            trigger="click",
        ),
        dbc.Popover(
            dbc.PopoverBody(
                dcc.Markdown(
                    f"""##### **Demo Projects**
Here we provide demo projects:
"""
                    + "\n".join(
                        [
                            get_subpackage_information(subpackage).description_md_1
                            for subpackage in list_subpackages
                        ]
                    )
                ),
            ),
            target="helper-pg05-2",
            trigger="click",
        ),
    ]
)


# ---------------------------------------------
# CALLBACK: Handle new session form logic
# ---------------------------------------------


@callback(
    Output("store_session_id", "data", allow_duplicate=True),
    Output("textarea-pg05-output_1", "children", allow_duplicate=True),
    Output("new_session_button", "disabled"),
    Output("url-pg05", "href", allow_duplicate=True),
    Input("new_session_button", "n_clicks"),
    Input("input_session_id", "value"),
    Input("input_subpackage_name", "value"),
    prevent_initial_call=True,
)
def save_session_id(n_clicks, session_id, subpackage_name):
    if callback_context.triggered_id in ["input_session_id", "input_subpackage_name"]:
        if session_id is not None and subpackage_name is not None:
            if not is_valid_session_id(session_id):
                return no_update, f"**{SESSION_ID_RULES}**", True, no_update
            workflow_state = load_content_from_db("workflow_state.json", session_id)
            if workflow_state is not None:
                return (
                    no_update,
                    "**This project name is in use, you can retrieve it with load project button.**",
                    True,
                    no_update,
                )
            return (
                no_update,
                "**Clicking the New Project Button to start a new project under this project name**",
                False,
                no_update,
            )
        return no_update, no_update, no_update, no_update

    UPLOAD_DIRECTORY = get_upload_directory(session_id)

    os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)

    workflow_state = load_content_from_db("workflow_state.json", session_id)
    if workflow_state is None:
        subpackage_names = [
            get_subpackage_information(subpackage).name
            for subpackage in list_subpackages
        ]
        target_names = [
            get_subpackage_information(subpackage).target_name
            for subpackage in list_subpackages
        ]
        dict_subpackage_name_target_name = dict(zip(subpackage_names, target_names))
        workflow_state = {
            "state": "uploading",
            "upload_finish": False,
            "test_finish": False,
            "featurizing_finish": False,
        }
        workflow_state["target_property"] = dict_subpackage_name_target_name[
            subpackage_name
        ]
        workflow_state["subpackage_name"] = subpackage_name
        save_content_in_db(workflow_state, "workflow_state.json", session_id)
    return (
        {"session_id": session_id} | workflow_state,
        f"Using {session_id} as project name. To proceed, please navigate to the Upload Page.",
        no_update,
        dash.get_relative_path("/upload"),
    )


# ---------------------------------------------
# CALLBACK: Resume an existing session
# ---------------------------------------------


@callback(
    Output("store_session_id", "data", allow_duplicate=True),
    Output("textarea-pg05-output_2", "children", allow_duplicate=True),
    Output("load_session_button", "disabled"),
    Output("url-pg05", "href", allow_duplicate=True),
    Input("load_session_button", "n_clicks"),
    Input("input_session_id_2", "value"),
    prevent_initial_call=True,
)
def save_session_id_2(n_clicks, session_id):
    if callback_context.triggered_id in ["input_session_id_2"]:
        if session_id is not None:
            if not is_valid_session_id(session_id):
                return no_update, f"**{SESSION_ID_RULES}**", True, no_update
            workflow_state = load_content_from_db("workflow_state.json", session_id)
            if workflow_state is None:
                return (
                    no_update,
                    "**We can't find an ongoing session under this project name. Please create a new project.**",
                    True,
                    no_update,
                )
            return (
                no_update,
                "**We found an ongoing session under this project name, click the load project button to continue.**",
                False,
                no_update,
            )
        return no_update, no_update, no_update, no_update

    UPLOAD_DIRECTORY = get_upload_directory(session_id)

    os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)

    workflow_state = load_content_from_db("workflow_state.json", session_id)
    return (
        {"session_id": session_id} | workflow_state,
        f"**Using {session_id} as project name. To proceed, please navigate to the Upload Page.**",
        no_update,
        dash.get_relative_path("/upload"),
    )


# ---------------------------------------------
# CALLBACK: Load a demo session
# ---------------------------------------------


@callback(
    Output("store_session_id", "data", allow_duplicate=True),
    Output("textarea-pg05-output_0", "children", allow_duplicate=True),
    Output("load_demo_session_button", "disabled"),
    Output("url-pg05", "href", allow_duplicate=True),
    Input("load_demo_session_button", "n_clicks"),
    Input("input_demo_session", "value"),
    prevent_initial_call=True,
)
def save_demo_session(n_clicks, demo_session):
    if callback_context.triggered_id in ["input_demo_session"]:
        if demo_session is not None:
            return no_update, no_update, False, no_update
        return no_update, no_update, no_update, no_update
    session_id = demo_session + "-" + str(uuid.uuid4())

    UPLOAD_DIRECTORY = get_upload_directory(session_id)

    os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)

    workflow_state = load_content_from_db("workflow_state.json", session_id)
    if workflow_state is None:
        workflow_state = {
            "state": "uploading",
            "upload_finish": False,
            "test_finish": False,
            "featurizing_finish": False,
        }
        demo_names = [
            get_subpackage_information(subpackage).demo_name
            for subpackage in list_subpackages
        ]
        subpackage_names = [
            get_subpackage_information(subpackage).name
            for subpackage in list_subpackages
        ]
        target_names = [
            get_subpackage_information(subpackage).target_name
            for subpackage in list_subpackages
        ]
        dict_demo_name_target_name = dict(zip(demo_names, target_names))
        dict_demo_name_subpackage_name = dict(zip(demo_names, subpackage_names))
        workflow_state["target_property"] = dict_demo_name_target_name[demo_session]
        workflow_state["id_demo"] = True
        workflow_state["subpackage_name"] = dict_demo_name_subpackage_name[demo_session]
        save_content_in_db(workflow_state, "workflow_state.json", session_id)
    return (
        {"session_id": session_id} | workflow_state,
        f"Using {session_id} as project name. To proceed, please navigate to the Upload Page.",
        no_update,
        dash.get_relative_path("/upload"),
    )
