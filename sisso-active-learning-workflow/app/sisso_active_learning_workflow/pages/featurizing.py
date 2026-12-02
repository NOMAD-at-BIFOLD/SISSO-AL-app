"""
Featurizing Page for SISSO Active Learning Workflow

This file implements the page logic and callbacks for selecting primary features
to be used by the SISSO model. Users can choose between predefined atomic features
and user-provided ones from uploaded spreadsheets. The selected features are then
integrated into the candidate and calculated datasets.

It supports:
- Feature selection UI with ag-Grid tables
- Handling both template-based (structure-dependent) and formula-based feature assignment
- Background task execution with Celery or Diskcache
- Automatic preloading of features from selected project type
- Configuration of SISSO parameters and workflow state update
"""

import dash
from dash import (
    dcc,
    html,
    callback,
    Output,
    Input,
    State,
    no_update,
    DiskcacheManager,
    CeleryManager,
)
import dash_bootstrap_components as dbc
import dash_ag_grid as dag
import os
import base64
from sisso_active_learning_workflow.helper.helper_mongodb import (
    load_content_from_db,
    save_content_in_db,
    load_df_from_db,
    save_df_in_db,
    load_large_content_from_db,
)
from sisso_active_learning_workflow.helper.helper_sessions import get_upload_directory
import io
from ase.db import connect
from sisso_active_learning_workflow.helper.helper_sisso_subpackages import (
    list_subpackages,
    get_subpackage_information,
)
from sisso_active_learning_workflow.helper.sisso_subpackages import save_file

from sisso_active_learning_workflow.helper.atomic_features import (
    atomic_features_descriptions,
    get_atomic_feature,
)

if "REDIS_URL" in os.environ:
    # Use Redis & Celery if REDIS_URL set as an env variable
    from celery import Celery

    celery_app = Celery(
        __name__, broker=os.environ["REDIS_URL"], backend=os.environ["REDIS_URL"]
    )
    background_callback_manager = CeleryManager(celery_app)

else:
    # Diskcache for non-production apps when developing locally
    import diskcache

    cache = diskcache.Cache("./cache")
    background_callback_manager = DiskcacheManager(cache)


dash.register_page(
    __name__,
    order=30,  # position of the page in the navigation
    path="/featurizing",  # represents the url text
    name="Featurizing",  # name of page, commonly used as name of link
    title="Featurizing",  # epresents the title of browser's tab
)


def template_atoms_from_template(lines_template):
    keys = set()
    for line in lines_template:
        words = line.split()
        if (words[0] == "atom" or words[0] == "atom_frac") and "[" in words[-1]:
            template_key = words[-1][1:-1]
            keys.add(template_key)
    return keys


columnDefs = [
    {"field": "feature", "checkboxSelection": True},
    {"field": "description"},
]
columnDefs_User_Provided = [
    {"field": "feature", "checkboxSelection": True},
]
options_dft = [
    {"feature": key, "description": description}
    for key, description in atomic_features_descriptions.items()
]

layout = html.Div(
    [
        dcc.Location(id="url-pg30", refresh="callback-nav"),
        dcc.Interval(
            id="interval-component-featurizing",
            interval=1 * 1000,  # in milliseconds
            n_intervals=0,
        ),
        dbc.Container(
            [
                dcc.Markdown(id="session_id_output_pg30"),
                dbc.Row(
                    [
                        dbc.Col(
                            dcc.Markdown("### SISSO"), width="auto", align="center"
                        ),
                        dbc.Col(
                            dbc.Button(
                                id="helper-pg30-sisso",
                                className="bi bi-info-circle",
                                color="primary",
                                size="md",
                            ),
                            width="auto",
                        ),
                    ],
                    style={"marginBottom": "20px"},
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            dcc.Markdown("### Primary Features"),
                            width="auto",
                            align="center",
                        ),
                        dbc.Col(
                            dbc.Button(
                                id="helper-pg30-primary-features",
                                className="bi bi-info-circle",
                                color="primary",
                                size="md",
                            ),
                            width="auto",
                        ),
                    ],
                    style={"marginBottom": "20px"},
                ),
                dbc.Row(
                    [
                        html.Div(id="tabs-content"),
                    ]
                ),
                dbc.Row(
                    [
                        html.Div(
                            id="textarea-pg30-output", style={"whiteSpace": "pre-line"}
                        ),
                    ]
                ),
            ]
        ),
        dbc.Popover(
            dbc.PopoverBody(
                dcc.Markdown(
                    """
##### **SISSO (Sure Independence Screening and Sparsifying Operator)**

SISSO is an artificial intelligence method utilized in this app to identify simple, interpretable machine learning models that accurately predict complex material properties. By selecting the most relevant features from a vast pool of descriptors, SISSO constructs concise mathematical expressions that capture the essential relationships governing material behavior. This approach accelerates the discovery and optimization of new materials by providing clear, physically meaningful insights into the factors determining their properties.

###### **Advantages of SISSO**

- **Interpretability:** Generates straightforward and understandable models, making it easier to grasp the underlying material behavior.
- **Efficiency:** Rapidly identifies the most relevant features from a large pool of potential descriptors, reducing computational complexity.
- **Accuracy:** Delivers precise predictions of complex material properties, enhancing reliability in material discovery.
- **Reduced Overfitting:** Employs sparsifying techniques to prevent overfitting, ensuring the models generalize well to unseen data.

---

##### **References**

- Ouyang, R., Curtarolo, S., Ahmetcik, E., Scheffler, M., & Ghiringhelli, L. M. SISSO: A compressed-sensing method for identifying the best low-dimensional descriptor in an immensity of offered candidates. *Physical Review Materials, 2*(8), 083802. (2018).

- Purcell, T. A., Scheffler, M., & Ghiringhelli, L. M. Recent advances in the SISSO method and their implementation in the SISSO++ code. *The Journal of Chemical Physics, 159*(11). (2023).


                """
                )
            ),
            target="helper-pg30-sisso",
            trigger="click",
        ),
        dbc.Popover(
            dbc.PopoverBody(
                dcc.Markdown(
                    """
### **Primary Features in SISSO**

In the **SISSO** methodology, **primary features** refer to the initial set of descriptors or variables derived directly from the raw data of the materials under study. These features represent fundamental properties or characteristics, such as atomic radii, electronegativity, or electronic configurations, that are essential for building predictive models.

We provide two options for selecting primary features in SISSO:

1. **User Provided Features**
   
   Users who bring their own data are typically most familiar with the target property and may have physical intuition about effective primary features. We allow users to include their own features by adding them as columns in the uploaded spreadsheet. Detailed instructions on the required format can be found on the **Upload Page**.

2. **Predefined Atomic Features**
   
   We also offer a collection of widely used atomic features, such as atomic radius and electronegativity, taken from the [**atomic-features-package**](https://gitlab.mpcdf.mpg.de/nomad-lab/ai-toolkit/packages/atomic-features-package). These features are optimized for SISSO analysis and can be easily imported into your project.


---


                """
                )
            ),
            target="helper-pg30-primary-features",
            trigger="click",
        ),
        dcc.ConfirmDialog(
            id="confirm-pg30",
            message="Please provide a session id in home page!",
        ),
    ]
)


@callback(
    Output("tabs-content", "children"),
    Output("textarea-pg30-output", "children"),
    Input("interval-component-featurizing", "n_intervals"),
    State("store_session_id", "data"),
)
def render_content(n_intervals, data_session_id):
    if n_intervals != 0:
        return no_update, no_update
    session_id = data_session_id["session_id"]
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    target_property = workflow_state["target_property"]
    output_info = ""
    if not workflow_state["upload_finish"]:
        output_info += "Not yet upload all the necessary information\n"
        return no_update, output_info
    button_disabled = False
    if not workflow_state["state"] in [
        "uploading",
        "featurizing",
        "test_sisso",
        "test_sisso_finish",
    ]:
        button_disabled = True
        output_info += "Already get into the active learning stage. Please restart with a new session id if another type of featurizing is needed."
    has_template = not (
        load_content_from_db("template.geometry.in", session_id) is None
    )
    template_atoms = []

    if has_template:
        buf = io.StringIO(
            base64.decodebytes(
                load_content_from_db("template.geometry.in", session_id)
                .encode("utf8")
                .split(b";base64,")[1]
            ).decode("utf8")
        )
        lines_template = buf.readlines()
        template_atoms = list(template_atoms_from_template(lines_template))
        template_atoms.sort()
    atomic_features_list = load_content_from_db("atomic_features_list.json", session_id)
    preload_user_provided_features_list = []
    if atomic_features_list is None:
        target_names = [
            get_subpackage_information(subpackage).target_name
            for subpackage in list_subpackages
        ]
        default_atomic_features_lists = [
            get_subpackage_information(subpackage).default_atomic_features_list
            for subpackage in list_subpackages
        ]
        default_preload_user_provided_features_lists = [
            get_subpackage_information(
                subpackage
            ).default_preload_user_provided_features_list
            for subpackage in list_subpackages
        ]
        dict_target_name_atomic_features_list = dict(
            zip(target_names, default_atomic_features_lists)
        )
        dict_preload_user_provided_features_list = dict(
            zip(target_names, default_preload_user_provided_features_lists)
        )
        if workflow_state["target_property"] in dict_target_name_atomic_features_list:
            atomic_features_list = dict_target_name_atomic_features_list[
                workflow_state["target_property"]
            ]
        else:
            atomic_features_list = []
        if (
            workflow_state["target_property"]
            in dict_preload_user_provided_features_list
        ):
            preload_user_provided_features_list = (
                dict_preload_user_provided_features_list[
                    workflow_state["target_property"]
                ]
            )

    df_calculated = load_df_from_db("calculated_materials_0.csv", session_id)
    options_user_provided = [
        {"feature": x}
        for x in df_calculated.columns
        if x not in template_atoms + ["material", "formula"] + [target_property]
    ]
    sisso_setting = load_content_from_db("sisso_run.json", session_id)
    primary_features = []
    if sisso_setting is not None:
        primary_features = sisso_setting["feature_columns"]
    for preload_feature in preload_user_provided_features_list:
        if preload_feature in df_calculated.columns:
            primary_features.append(preload_feature)
    return (
        html.Div(
            [
                dbc.Row(
                    [
                        dbc.Col(
                            html.H3("User Provided Features"),
                            width="auto",
                        ),
                    ]
                ),
                dag.AgGrid(
                    id="row-selection-checkbox-user-provided-features",
                    columnDefs=columnDefs_User_Provided,
                    rowData=options_user_provided,
                    columnSize="sizeToFit",
                    defaultColDef={"filter": True},
                    dashGridOptions={
                        "rowSelection": "multiple",
                        "suppressRowClickSelection": True,
                        "animateRows": False,
                    },
                    selectedRows=[
                        x
                        for x in options_user_provided
                        if x["feature"] in primary_features
                    ],
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            html.H3("Predefined Atomic Features"),
                            width="auto",
                        ),
                    ]
                ),
                dbc.Popover(
                    dbc.PopoverBody(
                        dcc.Markdown(
                            """
### **User Provided Features**
                    """
                        )
                    ),
                    target="helper-pg30-user-provided",
                    trigger="click",
                ),
                dbc.Popover(
                    dbc.PopoverBody(
                        dcc.Markdown(
                            """
### **Predefined Atomic Features**

We provide a set of **atomic features** in this app, derived from the [**atomic-features-package**](https://gitlab.mpcdf.mpg.de/nomad-lab/ai-toolkit/packages/atomic-features-package). These features can be integral to the SISSO analysis and are seamlessly integrated into this workflow.
By clicking the **Select Features and Continue** button, the selected features will be added into the spreadsheet.

#### **Key Aspects of Atomic Features**

- **Source:**  
  All atomic features are FHI-aims calculations (PBEsol functional) from the NOMAD **atomic-features-package**, ensuring reliability and consistency across analyses.

- **Integration with Template Geometry:**
  - **Template Atom Alignment:**  
    Each feature is automatically added to the spreadsheet based on the **template atoms** specified in the `geometry.in` file, and the matching column in the spreadsheet file.

- **Units:**  
  All atomic features are provided in **atomic units**.

                    """
                        )
                    ),
                    target="helper-pg30-atomic",
                    trigger="click",
                ),
                dag.AgGrid(
                    id="row-selection-checkbox-dft-atomic-features",
                    columnDefs=columnDefs,
                    rowData=options_dft,
                    columnSize="sizeToFit",
                    defaultColDef={"filter": True},
                    dashGridOptions={
                        "rowSelection": "multiple",
                        "suppressRowClickSelection": True,
                        "animateRows": False,
                    },
                    selectedRows=[
                        x for x in options_dft if x["feature"] in atomic_features_list
                    ],
                ),
                dbc.Col(
                    dbc.Button(
                        "Select Features and Continue",
                        id="add_features_button",
                        n_clicks=0,
                        style={"margin-top": "15px"},
                        disabled=button_disabled,
                    ),
                    width="auto",
                ),
                html.Div(id="info-content"),
                html.Div(id="info-add-features-content"),
            ]
        ),
        output_info,
    )


@callback(
    Output("info-content", "children"),
    Input("row-selection-checkbox-dft-atomic-features", "selectedRows"),
    Input("row-selection-checkbox-user-provided-features", "selectedRows"),
    State("store_session_id", "data"),
    prevent_initial_call=False,
)
def select_features(selected_atomic, selected_user_provided, data_session_id):
    if selected_atomic is None or selected_user_provided is None:
        return no_update
    session_id = data_session_id["session_id"]
    user_provided_features_list = [
        feature["feature"] for feature in selected_user_provided
    ]
    save_content_in_db(
        user_provided_features_list, "user_provided_features_list.json", session_id
    )
    atomic_features_list = [feature["feature"] for feature in selected_atomic]
    save_content_in_db(atomic_features_list, "atomic_features_list.json", session_id)
    output_text = "selected features:  \n"
    output_text += "In user provided features, we select: \n"
    for feature in user_provided_features_list:
        output_text += f"{feature}  "
    output_text += "\nIn atomic features, we select: \n"
    for feature in atomic_features_list:
        output_text += f"{feature}  "
    output_text = ""  # No need to output these information
    return html.Div(
        dbc.Container(
            [
                dbc.Row(
                    [
                        dbc.Col(
                            [dcc.Markdown(output_text, style={"textAlign": "center"})]
                        ),
                    ]
                ),
            ]
        )
    )


@callback(
    Output("info-add-features-content", "children"),
    Output("store_session_id", "data", allow_duplicate=True),
    Output("url-pg30", "href"),
    Input("add_features_button", "n_clicks"),
    State("store_session_id", "data"),
    background=True,
    manager=background_callback_manager,
    prevent_initial_call=True,
    running=[
        (Output("add_features_button", "disabled"), True, False),
        (
            Output("add_features_button", "children"),
            [dbc.Spinner(size="sm"), "Adding features"],
            "Select Features and Continue",
        ),
    ],
)
def add_features(n_clicks, data_session_id):
    if n_clicks == 0:
        return no_update, no_update, no_update
    session_id = data_session_id["session_id"]
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    output_text = (
        f"Selected features added to the calculated materials and candidate space"
    )
    has_template = not (
        load_content_from_db("template.geometry.in", session_id) is None
    )
    template_atoms = []
    if has_template:
        buf = io.StringIO(
            base64.decodebytes(
                load_content_from_db("template.geometry.in", session_id)
                .encode("utf8")
                .split(b";base64,")[1]
            ).decode("utf8")
        )
        lines_template = buf.readlines()
        template_atoms = list(template_atoms_from_template(lines_template))
        template_atoms.sort()
    else:
        UPLOAD_DIRECTORY = get_upload_directory(session_id)
        if not os.path.exists(os.path.join(UPLOAD_DIRECTORY, "structural_database.db")):
            content = load_large_content_from_db("structural_database.db", session_id)
            save_file(content, "structural_database.db", session_id)
        db = connect(os.path.join(UPLOAD_DIRECTORY, "structural_database.db"))

    df_calculated = load_df_from_db("calculated_materials_0.csv", session_id)
    df_candidate = load_df_from_db("candidate_materials_0.csv", session_id)

    def get_feature_from_db(atom, feature):
        return get_atomic_feature(atom, feature)

    def get_feature_from_formula_db(formula, feature, db):
        count_atoms = db.get(formula=formula).count_atoms()
        ret = 0.0
        ret_count = 0
        for atom, count in count_atoms.items():
            ret += get_atomic_feature(atom, feature) * count
            ret_count += count
        return ret / ret_count

    atomic_features_list = load_content_from_db("atomic_features_list.json", session_id)
    user_provided_features_list = load_content_from_db(
        "user_provided_features_list.json", session_id
    )
    if has_template:
        for atom in template_atoms:
            for feature in atomic_features_list:
                tmp = df_calculated[atom].apply(get_feature_from_db, args=(feature,))
                df_calculated[atom + "_" + feature] = tmp
                tmp = df_candidate[atom].apply(get_feature_from_db, args=(feature,))
                df_candidate[atom + "_" + feature] = tmp
    else:
        for feature in atomic_features_list:
            tmp = df_calculated["formula"].apply(
                get_feature_from_formula_db, args=(feature, db)
            )
            df_calculated[feature] = tmp
            tmp = df_candidate["formula"].apply(
                get_feature_from_formula_db, args=(feature, db)
            )
            df_candidate[feature] = tmp

    features_list = user_provided_features_list
    if has_template:
        for atom in template_atoms:
            for feature in atomic_features_list:
                features_list.append(atom + "_" + feature)
    else:
        for feature in atomic_features_list:
            features_list.append(feature)
    sisso_setting = load_content_from_db("sisso_run.json", session_id)
    if sisso_setting is None:
        sisso_setting = {
            "desc_dim": 2,
            "n_sis_select": 100,
            "max_rung": 2,
            "n_residual": 10,
            "opset": [
                "add",
                "sub",
                "mult",
                "div",
                "inv",
                "sq",
                "cb",
                "sqrt",
                "cbrt",
                "abs",
                "abs_diff",
                "log",
                "exp",
                "neg_exp",
            ],
            "prop_label": workflow_state["target_property"],
            "prop_unit": "eV/AA^3",
        }
    url_update = no_update
    if len(features_list) > 20:
        output_text = "Feature limit exceeded. Please select fewer than 20 features to maintain fast SISSO model training times."
    else:
        sisso_setting["feature_columns"] = features_list
        save_content_in_db(sisso_setting, "sisso_run.json", session_id)
        save_df_in_db(df_calculated, f"calculated_materials_feature_0.csv", session_id)
        save_df_in_db(df_candidate, f"candidate_materials_feature_0.csv", session_id)
        workflow_state["state"] = "featurizing"
        workflow_state["featurizing_finish"] = True
        save_content_in_db(workflow_state, "workflow_state.json", session_id)
        url_update = dash.get_relative_path("/model_training")
    return (
        html.Div(
            dbc.Container(
                [
                    dbc.Row(
                        [
                            dbc.Col(
                                [
                                    dcc.Markdown(
                                        output_text, style={"textAlign": "center"}
                                    )
                                ]
                            ),
                        ]
                    ),
                ]
            )
        ),
        data_session_id | workflow_state,
        url_update,
    )


@callback(
    Output("session_id_output_pg30", "children"),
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
        get_subpackage_information(subpackage).description_md_featurizing
        for subpackage in list_subpackages
    ]
    dict_demo_name_description = dict(zip(demo_names, descriptions))
    if demo_name_in_session_id in dict_demo_name_description:
        return dict_demo_name_description[demo_name_in_session_id]
    return no_update
