"""
Dash Page: Model Training with SISSO

This file implements the '/model_training' page of the AI-guided materials discovery web application.
It allows users to configure and run symbolic regression models using the SISSO method via the sissopp package.

Main Features:
- UI for setting SISSO hyperparameters (descriptor dimension, operator set, etc.)
- Background model training via Celery or Diskcache
- Live session-based workflow control and status monitoring
- Visualization of results: descriptor expressions, performance metrics, correlation plot, and property map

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
    ctx,
)
import plotly.express as px
import plotly.graph_objects as go
import dash_bootstrap_components as dbc
import pandas as pd
import numpy as np
import os
import shutil
from sisso_active_learning_workflow.helper.helper_mongodb import (
    load_content_from_db,
    save_content_in_db,
    load_df_from_db,
    save_df_in_db,
    create_targz,
    save_gz_as_bson,
)
from sisso_active_learning_workflow.helper.helper_sisso_subpackages import (
    list_subpackages,
    get_subpackage_information,
)

from sisso_active_learning_workflow.helper.helper_sessions import get_upload_directory
from sisso_active_learning_workflow.helper.helper_workflow_state import (
    get_step_error,
    reset_state_on_failure,
)
# SISSO
from sisso_active_learning_workflow.helper.sisso import SISSORegressor, load_model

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


def mat_map_from_model(model):
    feat_0_train = model.feats[0].value
    feat_1_train = model.feats[1].value
    f0_lims = [feat_0_train.min(), feat_0_train.max()]
    f1_lims = [feat_1_train.min(), feat_1_train.max()]
    xx, yy = np.meshgrid(
        np.linspace(f0_lims[0], f0_lims[1], 100),
        np.linspace(f1_lims[0], f1_lims[1], 100),
    )
    p_sisso = model.coefs[0][-1] + model.coefs[0][0] * xx + model.coefs[0][1] * yy
    fig = go.Figure()
    # Filled Contours (Equivalent to contourf)
    fig.add_trace(
        go.Contour(
            x=xx[0],  # Assuming xx is created using np.meshgrid
            y=yy[:, 0],
            z=p_sisso,
            colorscale="GnBu",
            colorbar={"title": "Target Property"},
            contours=dict(
                coloring="heatmap",
                start=np.min(p_sisso),
                end=np.max(p_sisso),
                size=(np.max(p_sisso) - np.min(p_sisso)) / 10,  # Approx. 500 levels
            ),
            line=dict(
                dash="dash",
                color="white",
                width=2,
            ),
            opacity=1.0,
            showscale=True,
            hoverinfo="none",
            name="Filled Contours",
        )
    )

    # Scatter Points
    fig.add_trace(
        go.Scatter(
            x=feat_0_train,
            y=feat_1_train,
            mode="markers",
            marker=dict(color="black"),
        )
    )

    # Update layout for better visualization
    fig.update_layout(
        margin=dict(t=20),
        xaxis_title="Descriptor 1",
        yaxis_title="Descriptor 2",
        template="plotly_white",
    )
    return fig


dash.register_page(
    __name__,
    order=35,  # position of the page in the navigation
    path="/model_training",  # represents the url text
    name="Model Training",  # name of page, commonly used as name of link
    title="Model Training",  # epresents the title of browser's tab
)

layout = html.Div(
    [
        dcc.Location(id="url-pg35", refresh="callback-nav"),
        dcc.Interval(
            id="interval-component-model_pretraining",
            interval=1 * 1000,  # in milliseconds
            n_intervals=0,
        ),
        dbc.Container(
            [
                dcc.Markdown(id="session_id_output_pg35"),
                dbc.Row(
                    [
                        html.Div(id="tabs-content-pg35"),
                    ]
                ),
                dbc.Row(
                    [
                        html.Div(
                            id="textarea-pg35-output", style={"whiteSpace": "pre-line"}
                        ),
                    ]
                ),
            ]
        ),
    ]
)


@callback(
    Output("tabs-content-pg35", "children"),
    Output("textarea-pg35-output", "children"),
    Input("interval-component-model_pretraining", "n_intervals"),
    State("store_session_id", "data"),
)
def render_content(n_intervals, data_session_id):
    if n_intervals != 0:
        return no_update, no_update
    session_id = data_session_id["session_id"]
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    output_info = ""
    if not workflow_state["upload_finish"]:
        output_info += "Not yet uploaded all the necessary information\n"
        return no_update, output_info
    if not workflow_state["state"] in [
        "uploading",
        "featurizing",
        "test_sisso",
        "test_sisso_finish",
    ]:
        output_info += "Already got into the active learning stage. Please restart with a new session id if another type of featurizing is needed."
    sisso_setting = load_content_from_db("sisso_run.json", session_id)
    df_calculated = load_df_from_db("calculated_materials_feature_0.csv", session_id)
    if df_calculated is None:
        df_calculated = load_df_from_db("calculated_materials_0.csv", session_id)
        save_df_in_db(df_calculated, "calculated_materials_feature_0.csv", session_id)
        df_candidate = load_df_from_db("candidate_materials_0.csv", session_id)
        save_df_in_db(df_candidate, "candidate_materials_feature_0.csv", session_id)
    primary_features = sisso_setting["feature_columns"]
    primary_features_text = """
    ##### Selected Primary Features:

    """ + ", ".join(
        primary_features
    )
    disable_next_button = True
    if workflow_state["test_finish"]:
        disable_next_button = False
    return (
        html.Div(
            [
                dbc.Container(
                    [
                        dbc.Row(
                            [
                                dbc.Col(
                                    html.H3("Model Training"),
                                    width="auto",
                                ),
                                dbc.Col(
                                    dbc.Button(
                                        id="helper-pg35-sisso",
                                        className="bi bi-info-circle py-0 px-1",
                                        style={"margin-left": "5px"},
                                    ),
                                    width="auto",
                                ),
                            ]
                        ),
                        dbc.Row(
                            [
                                dbc.Col(
                                    dcc.Markdown(primary_features_text),
                                ),
                            ]
                        ),
                        dbc.Row(
                            [
                                dbc.Col(
                                    [
                                        dbc.Popover(
                                            dbc.PopoverBody(
                                                dcc.Markdown(
                                                    """
### **Training the SISSO Model**

On this page, we train the SISSO model using the [**SISSO++**](https://gitlab.com/sissopp_developers/sissopp) package. For implementation details, we refer to the reference paper [1].

Here, we list the selected primary features from the featurizing page.

### **References**

[1] Purcell, T. A., Scheffler, M., & Ghiringhelli, L. M.  Recent advances in the SISSO method and their implementation in the SISSO++ code. *The Journal of Chemical Physics, 159*(11) (2023).

                                            """
                                                )
                                            ),
                                            target="helper-pg35-sisso",
                                            trigger="click",
                                        ),
                                    ]
                                ),
                            ]
                        ),
                        dbc.Row(
                            [
                                dbc.Col(
                                    html.H3("SISSO parameters"),
                                    width="auto",
                                ),
                                dbc.Col(
                                    dbc.Button(
                                        id="helper-pg35-sisso_parameters",
                                        className="bi bi-info-circle py-0 px-1",
                                        style={"margin-left": "5px"},
                                    ),
                                    width="auto",
                                ),
                            ]
                        ),
                        dbc.Row(
                            [
                                dbc.Col(
                                    [
                                        dbc.Popover(
                                            dbc.PopoverBody(
                                                dcc.Markdown(
                                                    """

##### **SISSO Input Parameters**

**SISSO** requires several input parameters to configure the model effectively. These parameters control feature selection and model construction. For detailed descriptions of each parameter, refer to the [SISSO++ reference page](https://sissopp_developers.gitlab.io/sissopp/quick_start/code_ref.html#sisso-json).

Click the **Show SISSO parameters** button to display the key input parameters for the SISSO model.

                                            """
                                                )
                                            ),
                                            target="helper-pg35-sisso_parameters",
                                            trigger="click",
                                        ),
                                    ]
                                ),
                            ]
                        ),
                        dbc.Row(
                            [
                                dbc.Col(
                                    dbc.Button(
                                        "Show SISSO parameters",
                                        id="collapse_sisso_input_button",
                                        className="mb-3",
                                        n_clicks=0,
                                    ),
                                    width={"size": "auto", "offset": 2},
                                ),
                            ]
                        ),
                        dbc.Collapse(
                            dbc.Card(
                                dbc.CardBody(
                                    [
                                        dbc.Row(
                                            dcc.Markdown(
                                                f"## SISSO input parameters",
                                                style={"textAlign": "center"},
                                            ),
                                        ),
                                        dbc.Row(
                                            [
                                                dbc.Col(
                                                    dbc.InputGroup(
                                                        [
                                                            dbc.Button(
                                                                id="helper-pg35_desc_dim",
                                                                className="bi bi-info-circle py-0 px-1",
                                                            ),
                                                            dbc.Popover(
                                                                dbc.PopoverBody(
                                                                    dcc.Markdown(
                                                                        "The maximum dimension of the model to be created. For this tutorial, we are limiting it to 2D for performance reasons."
                                                                    )
                                                                ),
                                                                target="helper-pg35_desc_dim",
                                                                trigger="click",
                                                            ),
                                                            dbc.InputGroupText(
                                                                f"desc_dim",
                                                                style={
                                                                    "textAlign": "center"
                                                                },
                                                            ),
                                                            dbc.Input(
                                                                id="input_desc_dim",
                                                                type="number",
                                                                min=2,
                                                                max=2,
                                                                value=sisso_setting[
                                                                    "desc_dim"
                                                                ],
                                                            ),
                                                        ]
                                                    ),
                                                    width={"size": 8, "offset": 2},
                                                ),
                                            ]
                                        ),
                                        dbc.Row(
                                            [
                                                dbc.Col(
                                                    dbc.InputGroup(
                                                        [
                                                            dbc.Button(
                                                                id="helper-pg35_n_sis_select",
                                                                className="bi bi-info-circle py-0 px-1",
                                                            ),
                                                            dbc.Popover(
                                                                dbc.PopoverBody(
                                                                    dcc.Markdown(
                                                                        "The number of features that SIS selects over each iteration"
                                                                    )
                                                                ),
                                                                target="helper-pg35_n_sis_select",
                                                                trigger="click",
                                                            ),
                                                            dbc.InputGroupText(
                                                                f"n_sis_select",
                                                                style={
                                                                    "textAlign": "center"
                                                                },
                                                            ),
                                                            dbc.Input(
                                                                id="input_n_sis_select",
                                                                type="number",
                                                                min=1,
                                                                max=1000,
                                                                value=sisso_setting[
                                                                    "n_sis_select"
                                                                ],
                                                            ),
                                                        ]
                                                    ),
                                                    width={"size": 8, "offset": 2},
                                                ),
                                            ]
                                        ),
                                        dbc.Row(
                                            [
                                                dbc.Col(
                                                    dbc.InputGroup(
                                                        [
                                                            dbc.Button(
                                                                id="helper-pg35_max_rung",
                                                                className="bi bi-info-circle py-0 px-1",
                                                            ),
                                                            dbc.Popover(
                                                                dbc.PopoverBody(
                                                                    dcc.Markdown(
                                                                        "The maximum rung of the feature (height of the tallest possible binary expression tree - 1)"
                                                                    )
                                                                ),
                                                                target="helper-pg35_max_rung",
                                                                trigger="click",
                                                            ),
                                                            dbc.InputGroupText(
                                                                f"max_rung",
                                                                style={
                                                                    "textAlign": "center"
                                                                },
                                                            ),
                                                            dbc.Input(
                                                                id="input_max_rung",
                                                                type="number",
                                                                min=1,
                                                                max=2,
                                                                value=sisso_setting[
                                                                    "max_rung"
                                                                ],
                                                            ),
                                                        ]
                                                    ),
                                                    width={"size": 8, "offset": 2},
                                                ),
                                            ]
                                        ),
                                        dbc.Row(
                                            [
                                                dbc.Col(
                                                    dbc.InputGroup(
                                                        [
                                                            dbc.Button(
                                                                id="helper-pg35_n_residual",
                                                                className="bi bi-info-circle py-0 px-1",
                                                            ),
                                                            dbc.Popover(
                                                                dbc.PopoverBody(
                                                                    dcc.Markdown(
                                                                        "Number of residuals used to select the next subset of materials in the iteration. (Affects SIS after the 1D model)"
                                                                    )
                                                                ),
                                                                target="helper-pg35_n_residual",
                                                                trigger="click",
                                                            ),
                                                            dbc.InputGroupText(
                                                                f"n_residual",
                                                                style={
                                                                    "textAlign": "center"
                                                                },
                                                            ),
                                                            dbc.Input(
                                                                id="input_n_residual",
                                                                type="number",
                                                                min=1,
                                                                max=50,
                                                                value=sisso_setting[
                                                                    "n_residual"
                                                                ],
                                                            ),
                                                        ]
                                                    ),
                                                    width={"size": 8, "offset": 2},
                                                ),
                                            ]
                                        ),
                                        dbc.Row(
                                            [
                                                dbc.Col(
                                                    dbc.InputGroup(
                                                        [
                                                            dbc.Button(
                                                                id="helper-pg35_opset",
                                                                className="bi bi-info-circle py-0 px-1",
                                                            ),
                                                            dbc.Popover(
                                                                dbc.PopoverBody(
                                                                    dcc.Markdown(
                                                                        "A list containing the set of all operators that will be used during the feature creation step of SISSO."
                                                                    )
                                                                ),
                                                                target="helper-pg35_opset",
                                                                trigger="click",
                                                            ),
                                                            dbc.InputGroupText(
                                                                f"opset",
                                                                style={
                                                                    "textAlign": "center"
                                                                },
                                                            ),
                                                        ]
                                                    ),
                                                    width={"size": 8, "offset": 2},
                                                ),
                                            ]
                                        ),
                                        dbc.Row(
                                            [
                                                dbc.Col(
                                                    dbc.Checklist(
                                                        id="input_opset",
                                                        options=[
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
                                                        value=sisso_setting["opset"],
                                                        inline=True,
                                                    ),
                                                    width={"size": 8, "offset": 2},
                                                ),
                                            ]
                                        ),
                                    ],
                                )
                            ),
                            id="collapse_sisso_input",
                            is_open=False,
                        ),
                        dbc.Row(
                            [
                                dbc.Col(
                                    [
                                        dbc.Button(
                                            "Model Training",
                                            id="test_sisso_button",
                                            n_clicks=0,
                                            style={"margin-top": "15px"},
                                            disabled=False,
                                        ),
                                    ],
                                    width={"size": "auto", "offset": 2},
                                ),
                            ]
                        ),
                        dbc.Row(
                            [
                                dbc.Col(
                                    [
                                        dbc.Button(
                                            "Next",
                                            id="next_button_pg35",
                                            n_clicks=0,
                                            style={"margin-top": "15px"},
                                            disabled=disable_next_button,
                                        ),
                                    ],
                                    width={"size": "auto", "offset": 2},
                                ),
                            ]
                        ),
                        dbc.Row(
                            html.Div(id="info-content-2"),
                        ),
                        html.P(id="placeholder-pg35"),
                        dcc.Interval(
                            id="check-job-status-interval-component-test-sisso",
                            interval=10 * 1000,  # in milliseconds
                            n_intervals=0,
                        ),
                    ]
                ),
            ]
        ),
        output_info,
    )


@callback(
    Output("placeholder-pg35", "children"),
    Output("next_button_pg35", "disabled"),
    Input("test_sisso_button", "n_clicks"),
    State("input_desc_dim", "value"),
    State("input_n_sis_select", "value"),
    State("input_max_rung", "value"),
    State("input_n_residual", "value"),
    State("input_opset", "value"),
    State("store_session_id", "data"),
    background=True,
    manager=background_callback_manager,
    prevent_initial_call=True,
    running=[
        (Output("test_sisso_button", "disabled"), True, True),
        (
            Output("test_sisso_button", "children"),
            [dbc.Spinner(size="sm"), "SISSO running ..."],
            [
                dbc.Spinner(size="sm"),
                "SISSO report generating ... (this takes ~5 seconds)",
            ],
        ),
    ],
)
def test_sisso(
    n_clicks,
    desc_dim,
    n_sis_select,
    max_rung,
    n_residual,
    opset,
    data_session_id,
):
    if n_clicks == 0:
        return no_update, no_update
    session_id = data_session_id["session_id"]
    # if the training fails, the model has to be trained again
    with reset_state_on_failure(
        session_id, "model_training", "featurizing", test_finish=False
    ):
        return train_sisso_model(
            desc_dim, n_sis_select, max_rung, n_residual, opset, data_session_id
        )


def train_sisso_model(
    desc_dim,
    n_sis_select,
    max_rung,
    n_residual,
    opset,
    data_session_id,
):
    session_id = data_session_id["session_id"]
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    workflow_state["state"] = "test_sisso"
    target_property = workflow_state["target_property"]
    sisso_setting = load_content_from_db("sisso_run.json", session_id)
    primary_features = sisso_setting["feature_columns"]
    save_content_in_db(workflow_state, "workflow_state.json", session_id)
    df_calculated = load_df_from_db("calculated_materials_feature_0.csv", session_id)
    df_calculated["active_learning_iteration"] = -1
    df_calculated["acquisition_strategy"] = "None"
    save_df_in_db(df_calculated, "calculated_materials_feature_run.csv", session_id)
    df_candidate = load_df_from_db("candidate_materials_feature_0.csv", session_id)
    save_df_in_db(df_candidate, "candidate_materials_feature_run.csv", session_id)
    sisso = SISSORegressor(
        allowed_ops=opset,
        n_dim=desc_dim,
        max_rung=max_rung,
        n_sis_select=n_sis_select,
        n_residual=n_residual,
    )
    UPLOAD_DIRECTORY = get_upload_directory(session_id)
    sisso.workdir = os.path.join(UPLOAD_DIRECTORY, "sisso_active_learning_folder/test")
    if os.path.exists(sisso.workdir):
        shutil.rmtree(sisso.workdir)
    sisso.clean_workdir = False
    X_train = df_calculated[primary_features]
    y_train = df_calculated[target_property].rename("Ref value")
    sisso.fit(X_train, y_train)
    create_targz(sisso.workdir, sisso.workdir + ".tar.gz")
    save_gz_as_bson(sisso.workdir + ".tar.gz", -1, "sisso_fit", session_id)
    model = load_model(sisso.workdir + f"/models/train_dim_{desc_dim}_model_0.dat")
    output_text = f"""
### SISSO Model Report

Model : c0 + c1 \\* descriptor1 + c2 \\* descriptor2

descriptor1 : {model.feats[0].expr}

descriptor2 : {model.feats[1].expr}

c0 = {model.coefs[0][-1]:.2g}, c1 = {model.coefs[0][0]:.2g}, c2 = {model.coefs[0][1]:.2g}

R2 : {round(model.r2,2)}

RMSE : {round(model.rmse,2)}

         """
    save_content_in_db(output_text, "text_test_sisso.json", session_id)
    y_model = pd.Series(model.eval_many(X_train)).rename("SISSO value")
    df_sisso = pd.concat([y_train, y_model], axis=1)
    save_df_in_db(df_sisso, "df_test_sisso.json", session_id)
    prop_label = target_property
    prop_unit = target_property.split("(")[1].split(")")[0]
    sisso_setting["desc_dim"] = desc_dim
    sisso_setting["n_sis_select"] = n_sis_select
    sisso_setting["max_rung"] = max_rung
    sisso_setting["n_residual"] = n_residual
    sisso_setting["opset"] = opset
    sisso_setting["prop_label"] = prop_label
    sisso_setting["prop_unit"] = prop_unit

    save_content_in_db(sisso_setting, "sisso_run.json", session_id)
    workflow_state["state"] = "test_sisso_finish"
    workflow_state["test_finish"] = True
    save_content_in_db(workflow_state, "workflow_state.json", session_id)

    return no_update, False


@callback(
    Output("info-content-2", "children"),
    Output("test_sisso_button", "disabled"),
    Output("test_sisso_button", "children"),
    Input("check-job-status-interval-component-test-sisso", "n_intervals"),
    Input("input_desc_dim", "value"),
    Input("input_n_sis_select", "value"),
    Input("input_max_rung", "value"),
    Input("input_n_residual", "value"),
    State("store_session_id", "data"),
)
def update_test_sisso_status(n, v1, v2, v3, v4, data_session_id):
    button_disabled_input = False
    if v1 is None or v2 is None or v3 is None or v4 is None:
        button_disabled_input = True
    if ctx.triggered_id in [
        "input_desc_dim",
        "input_n_sis_select",
        "input_max_rung",
        "input_n_residual",
    ]:
        return no_update, button_disabled_input, no_update
    session_id = data_session_id["session_id"]
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    output_text = ""
    button_disabled = False
    UPLOAD_DIRECTORY = get_upload_directory(session_id)
    sisso_workdir = os.path.join(UPLOAD_DIRECTORY, "sisso_active_learning_folder/test")
    if not workflow_state["state"] in [
        "uploading",
        "featurizing",
        "test_sisso",
        "test_sisso_finish",
    ]:
        button_disabled = True
    if workflow_state["state"] == "test_sisso":
        output_text = "test sisso running"
        return (
            html.Div(
                [
                    dbc.Row(
                        [
                            dbc.Col(
                                [
                                    dcc.Markdown(
                                        output_text, style={"textAlign": "center"}
                                    ),
                                ]
                            ),
                        ]
                    ),
                ]
            ),
            True,
            [dbc.Spinner(size="sm"), "SISSO running ..."],
        )
    elif workflow_state["state"] in ["uploading", "featurizing"]:
        error = get_step_error(workflow_state, "model_training")
        return (
            (
                dbc.Alert(f"The model training has failed. {error}", color="danger")
                if error
                else no_update
            ),
            button_disabled or button_disabled_input,
            "Model Training",
        )
    else:
        output_text = load_content_from_db("text_test_sisso.json", session_id)
        df_sisso = load_df_from_db("df_test_sisso.json", session_id)
        model = load_model(sisso_workdir + f"/models/train_dim_2_model_0.dat")
        return (
            html.Div(
                [
                    dbc.Row(
                        [
                            dbc.Col(
                                [
                                    dcc.Markdown(
                                        output_text, style={"textAlign": "center"}
                                    ),
                                ]
                            ),
                        ]
                    ),
                    dbc.Row(
                        [
                            dbc.Col(
                                [
                                    dbc.Row(
                                        [dcc.Markdown("### Correlation Plot")],
                                        justify="center",
                                    ),
                                    dbc.Row(
                                        dcc.Graph(
                                            id="graph",
                                            figure=px.scatter(
                                                df_sisso, x="Ref value", y="SISSO value"
                                            ),
                                        )
                                    ),
                                ],
                                xs=12,
                                sm=12,
                                md=12,
                                lg=6,
                                xl=6,
                                xxl=6,
                            ),
                            dbc.Col(
                                [
                                    dbc.Row(
                                        [dcc.Markdown("### Materials Property Map")],
                                        justify="center",
                                    ),
                                    dbc.Row(
                                        dcc.Graph(
                                            id="graph2",
                                            figure=mat_map_from_model(model),
                                        )
                                    ),
                                ],
                                xs=12,
                                sm=12,
                                md=12,
                                lg=6,
                                xl=6,
                                xxl=6,
                            ),
                        ]
                    ),
                ]
            ),
            button_disabled or button_disabled_input,
            "Model Training",
        )


@callback(
    Output("collapse_sisso_input", "is_open"),
    [Input("collapse_sisso_input_button", "n_clicks")],
    [State("collapse_sisso_input", "is_open")],
)
def toggle_collapse(n, is_open):
    if n:
        return not is_open
    return is_open


@callback(
    Output("store_session_id", "data", allow_duplicate=True),
    Output("url-pg35", "href"),
    Input("next_button_pg35", "n_clicks"),
    State("store_session_id", "data"),
    prevent_initial_call=True,
)
def next_step(n_clicks, data_session_id):
    if n_clicks == 0:
        return no_update, no_update
    session_id = data_session_id["session_id"]
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    return data_session_id | workflow_state, dash.get_relative_path("/active_learning")


@callback(
    Output("session_id_output_pg35", "children"),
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
        get_subpackage_information(subpackage).description_md_model_training
        for subpackage in list_subpackages
    ]
    dict_demo_name_description = dict(zip(demo_names, descriptions))
    if demo_name_in_session_id in dict_demo_name_description:
        return dict_demo_name_description[demo_name_in_session_id]
    return no_update
