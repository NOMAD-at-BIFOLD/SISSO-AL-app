"""
Dash Page: Active Learning with SISSO

This file implements the '/active_learning' page of the AI-guided materials discovery web application.
It performs Bayesian optimization-based active learning using the SISSO symbolic regression model.
Users select an acquisition strategy and calculation method (either copying precalculated data or running
FHI-aims simulations), after which the app iteratively selects candidate materials, evaluates their properties,
and retrains the SISSO model.

Main Components:
- Acquisition strategy selection (Random, PI, EI, LCB, UCB, MLI)
- Target property calculation (copy from file or run FHI-aims via Atomate2 workflows)
- Real-time session tracking and MongoDB-based workflow state management
- Model retraining and property prediction using SISSO
- Dynamic dashboard elements for materials table updates, statistics visualization, and model plots
"""

import dash
from dash import (
    dcc,
    html,
    callback,
    Input,
    Output,
    State,
    DiskcacheManager,
    CeleryManager,
    no_update,
)
import plotly.express as px
import plotly.graph_objects as go
import dash_bootstrap_components as dbc
import dash_ag_grid as dag
import pandas as pd
import os
import shutil
from sisso_active_learning_workflow.helper.helper import (
    sisso_ensemble,
    AcquisitionFunction,
    exclude_uncertain_candidates,
    get_max_uncertainty,
)
from sisso_active_learning_workflow.helper.helper_atomate2_eos import (
    str_jobflow_status,
    copy_jobflow_aims_file,
)
import numpy as np

import ase.io
import base64
from sisso_active_learning_workflow.helper.helper_mongodb import (
    load_content_from_db,
    save_content_in_db,
    load_df_from_db,
    save_df_in_db,
    save_gz_as_bson,
    create_targz,
)
from sisso_active_learning_workflow.helper.helper_sessions import get_upload_directory
from sisso_active_learning_workflow.helper.helper_workflow_state import (
    get_step_error,
    reset_state_on_failure,
)
import io
from sisso_active_learning_workflow.helper.helper_sisso_subpackages import (
    list_subpackages,
    get_subpackage_information,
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
            line=dict(dash="dash", color="white", width=2),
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


def instantiation_from_template(lines_template, input_dict):
    lines = []
    keys = input_dict.keys()
    for line in lines_template:
        words = line.split()
        if (words[0] == "atom" or words[0] == "atom_frac") and "[" in words[-1]:
            template_key = words[-1][1:-1]
            if template_key in keys:
                lines.append(
                    line.replace("[" + template_key + "]", input_dict[template_key])
                )
            else:
                lines.append(line)
        else:
            lines.append(line)
    return lines


def template_atoms_from_template(lines_template):
    keys = set()
    for line in lines_template:
        words = line.split()
        if (words[0] == "atom" or words[0] == "atom_frac") and "[" in words[-1]:
            template_key = words[-1][1:-1]
            keys.add(template_key)
    return keys


dash.register_page(
    __name__,
    order=40,  # position of the page in the navigation
    path="/active_learning",
    name="Active Learning",
    title="Active Learning",
    description="The active learning step.",
)

layout = html.Div(
    [
        dcc.ConfirmDialog(
            id="confirm-pg40",
            message="Please provide a session id in home page!",
        ),
        dbc.Popover(
            dbc.PopoverBody(
                dcc.Markdown(
                    """

In this app, we use a bayesian optimization strategy to actively explore the materials space. User will first select an **Acquisition strategy** and **Calculation method**, and then click the **next material** button to initiate the active learning process.

1. **Acquire Material via Acquisition Strategy**
   
   - **Acquisition Strategy Activation:**  
     Upon clicking the **Next Material** button, the selected **Acquisition strategy** is triggered. This strategy employs Bayesian Optimization techniques to intelligently select the next material to evaluate.
   
   - **Balancing Exploration and Exploitation:**  
     The **Acquisition strategy** ensures a balanced approach by exploring new areas within the materials space while exploiting regions with known promising properties. This balance optimizes the efficiency and effectiveness of the material discovery process.

2. **Determine Target Property via Calculation Method**
   
   - **Calculation Method Execution:**  
     After selecting the material, the **Calculation method** determines the value of its target property.
     
     - **Copy Precalculated Data:**  
       If the target property is already calculated and provided in the candidate materials spreadsheet. The app copies this precalculated value directly into the dataset.
     
     - **On-the-Fly Calculation (Optional):**  
       Alternatively, the target property can be calculated in real-time using the **FHI-aims** package (the **FHI-aims Workflow** option). This option requires FHI-aims and a jobflow-remote project to be set up for the app, and additional computational resources.

3. **Update Material Spaces**
   
   - **Transition from Candidate to Calculated Space:**  
     Once the target property is determined, the evaluated material is moved from the **Candidate Space** to the **Calculated Space**.
                """
                ),
            ),
            target="helper-pg40",
            trigger="click",
        ),
        html.P(id="placeholder-pg40"),
        html.P(id="placeholder-pg40-2"),
        dcc.Interval(
            id="check-job-status-interval-component",
            interval=10 * 1000,  # in milliseconds
            n_intervals=0,
        ),
        dbc.Container(
            [
                dbc.Row(
                    dcc.Markdown(
                        id="session_id_output_pg40", style={"whiteSpace": "pre-line"}
                    ),
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            html.H3("Active Learning"),
                            width="auto",
                        ),
                        dbc.Col(
                            [
                                dbc.Button(
                                    id="helper-pg40",
                                    className="bi bi-info-circle py-0 px-1",
                                    style={"margin-left": "5px"},
                                ),
                            ],
                            width="auto",
                        ),
                    ]
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dbc.InputGroup(
                                    [
                                        dbc.InputGroupText(
                                            f"Acquisition strategy:",
                                            style={"textAlign": "center"},
                                        ),
                                        dbc.Button(
                                            id="helper-pg40_acquisition_strategy",
                                            className="bi bi-info-circle py-0 px-1",
                                        ),
                                        dbc.Popover(
                                            dbc.PopoverBody(
                                                dcc.Markdown(
                                                    """
##### **Acquisition Strategy**

The **Acquisition strategy** is a pivotal component of bayesian optimization, guiding the selection of the next material to evaluate by balancing exploration and exploitation within the materials space. In this app, we offer four acquisition options. An introduction to acquisition functions can be found in [this blog](https://anhosu.com/post/acquisition-functions-r/) and the references therin. For the example of finding high bulk modulus pervoskites, we set a target bulk modulus of 1.35 eV/AA^3.

1. **Random**
   
   - **Description:**  
     Selects the next material to evaluate randomly from the candidate pool.
   
   - **Use Case:**  
     Ideal for unbiased exploration of the materials space, ensuring a diverse range of materials are considered without any predetermined bias.

2. **Probability of Improvement (PI)**
   
   - **Description:**  
     Chooses materials based on the probability that they will improve upon the current best result.
   
   - **Use Case:**  
     Focuses on exploitation by prioritizing materials that have a high likelihood of yielding better properties than the existing best, thereby refining the search towards promising areas.

3. **Expected Improvement (EI)**
   
   - **Description:**  
     Selects materials that are expected to provide the greatest improvement over the current best result.
   
   - **Use Case:**  
     Balances exploration and exploitation by considering both the potential for improvement and the uncertainty in predictions, making it effective for efficiently navigating the materials space.

4. **Upper Confidence Bound (UCB)**
   
   - **Description:**  
     Picks materials with the highest upper confidence bounds, combining both high predicted performance and uncertainty.
   
   - **Use Case:**  
     Strikes a balance between exploitation and exploration by selecting materials that not only show promise based on current data but also possess a degree of uncertainty that could lead to significant improvements.

                                 """
                                                ),
                                            ),
                                            target="helper-pg40_acquisition_strategy",
                                            trigger="click",
                                        ),
                                        dbc.RadioItems(
                                            id="input_acquisition_strategy",
                                            options=[
                                                "Random",
                                                "PI",
                                                "EI",
                                                # "LCB",
                                                "UCB",
                                                # "MLI",
                                            ],
                                            value="Random",
                                            inline=True,
                                            style={"margin-left": "10px"},
                                        ),
                                    ]
                                ),
                            ],
                            width="auto",
                        ),
                    ],
                    style={"marginTop": 10, "marginBottom": 10},
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dbc.InputGroup(
                                    [
                                        dbc.InputGroupText(
                                            "Exploration parameter:",
                                            style={"textAlign": "center"},
                                        ),
                                        dbc.Button(
                                            id="helper-pg40_exploration_parameter",
                                            className="bi bi-info-circle py-0 px-1",
                                        ),
                                        dbc.Popover(
                                            dbc.PopoverBody(
                                                dcc.Markdown(
                                                    """
##### **Exploration Parameter**

The **exploration parameter** controls the balance between exploration and exploitation in acquisition strategies. Higher values encourage more exploration of uncertain regions, while lower values focus on exploiting known promising areas.

**Note**: The Random strategy does not use exploration parameters, and the PI strategy always uses the value 0.01.
                                """
                                                ),
                                            ),
                                            target="helper-pg40_exploration_parameter",
                                            trigger="click",
                                        ),
                                        dbc.Input(
                                            id="input_exploration_parameter",
                                            type="number",
                                            value=0.01,  # Default for EI
                                            min=0.0,  # Minimum value of 0
                                            max=50.0,  # Maximum value of 1
                                            step=0.01,  # Increments of 0.01
                                            disabled=True,  # Initially disabled for "Random"
                                            style={"margin-left": "10px"},
                                        ),
                                    ]
                                ),
                            ],
                            width="auto",
                        ),
                    ],
                    style={"marginTop": 10, "marginBottom": 10},
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dbc.InputGroup(
                                    [
                                        dbc.InputGroupText(
                                            f"Calculation method:",
                                            style={"textAlign": "center"},
                                        ),
                                        dbc.Button(
                                            id="helper-pg40_calculation_method",
                                            className="bi bi-info-circle py-0 px-1",
                                        ),
                                        dbc.Popover(
                                            dbc.PopoverBody(
                                                dcc.Markdown(
                                                    """
#####   **Calculation Method**  
The **Calculation Method** determines the value of the target property of a material.
     
  - **Copy Precalculated Data:**  
    If the target property is already calculated and provided in the candidate materials spreadsheet. The app copies this precalculated value directly into the dataset.
  
  - **On-the-Fly Calculation:**  
    Alternatively, the target property can be calculated in real-time using the **FHI-aims** package (the **FHI-aims Workflow** option). This option requires FHI-aims and a jobflow-remote project to be set up for the app, and additional computational resources, see the [documentation](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/usage/fhi-aims/).
                                 """
                                                ),
                                            ),
                                            target="helper-pg40_calculation_method",
                                            trigger="click",
                                        ),
                                        dbc.RadioItems(
                                            id="input_calculation_method",
                                            options=[
                                                {"label": "Copy", "value": "Copy"},
                                                {
                                                    "label": "FHI-aims Workflow",
                                                    "value": "FHI-aims Workflow",
                                                },
                                            ],
                                            value="Copy",
                                            style={"margin-left": "10px"},
                                            inline=True,
                                        ),
                                    ]
                                ),
                            ],
                            width="auto",
                        ),
                    ],
                    style={"marginTop": 10, "marginBottom": 10},
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                dbc.InputGroup(
                                    [
                                        dbc.Button(
                                            "Next material",
                                            id="next_material_button",
                                            n_clicks=0,
                                            disabled=True,
                                        ),
                                        dbc.InputGroupText("run acquisition for"),
                                        dbc.Input(
                                            id="input_al_iter",
                                            type="number",
                                            value=1,
                                            min=1,
                                            max=5,
                                            step=1,
                                        ),
                                        dbc.InputGroupText("iterations"),
                                    ],
                                )
                            ],
                            width="auto",
                        ),
                    ],
                    style={"marginTop": 10, "marginBottom": 10},
                    align="center",
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                html.Div(
                                    id="textarea-geometry-output",
                                    style={"whiteSpace": "pre-line"},
                                )
                            ]
                        ),
                        dbc.Col(
                            [
                                html.Div(
                                    id="textarea-job-status-output",
                                    style={"whiteSpace": "pre-line"},
                                )
                            ]
                        ),
                    ]
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            html.H3("Statistics and Results"),
                            width="auto",
                        ),
                    ]
                ),
                dbc.Row(
                    [
                        html.Div(id="output-data"),
                    ]
                ),
            ]
        ),
    ]
)


@callback(
    Output("input_exploration_parameter", "value"),
    Output("input_exploration_parameter", "disabled"),
    Input("input_acquisition_strategy", "value"),
    prevent_initial_call=False,
)
def update_exploration_parameter(acquisition_strategy):
    """Update exploration parameter defaults and enabled state based on acquisition strategy."""
    if acquisition_strategy == "Random":
        return 0.01, True  # Disabled for Random
    elif acquisition_strategy == "PI":
        return 0.0, False
    elif acquisition_strategy == "EI":
        return 0.01, False
    elif acquisition_strategy in ["UCB", "LCB"]:
        return 0.5, False
    else:
        return 0.5, False


@callback(
    Output("placeholder-pg40", "children"),
    Input("next_material_button", "n_clicks"),
    State("input_acquisition_strategy", "value"),
    State("input_calculation_method", "value"),
    State("input_exploration_parameter", "value"),
    State("input_al_iter", "value"),
    State("store_session_id", "data"),
    background=True,
    manager=background_callback_manager,
    prevent_initial_call=True,
    running=[
        (Output("next_material_button", "disabled"), True, True),
        (
            Output("next_material_button", "children"),
            [dbc.Spinner(size="sm"), "Acquisition running ..."],
            [dbc.Spinner(size="sm"), "Acquisition finishing ..."],
        ),
    ],
)
def update_output_multi(
    n_clicks,
    acquisition_strategy,
    calculation_method,
    exploration_param,
    n_iter,
    data_session_id,
):
    if n_iter is None:
        return no_update
    for i in range(n_iter):
        update_output(
            n_clicks,
            acquisition_strategy,
            calculation_method,
            exploration_param,
            data_session_id,
        )


def update_output(
    n_clicks,
    acquisition_strategy,
    calculation_method,
    exploration_param,
    data_session_id,
):
    session_id = data_session_id["session_id"]
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    # if the iteration fails, the project goes back to the state before it:
    # the data of the project is saved only at the end of an iteration
    with reset_state_on_failure(session_id, "active_learning", workflow_state["state"]):
        return run_active_learning_iteration(
            n_clicks,
            acquisition_strategy,
            calculation_method,
            exploration_param,
            data_session_id,
        )


def run_active_learning_iteration(
    n_clicks,
    acquisition_strategy,
    calculation_method,
    exploration_param,
    data_session_id,
):
    session_id = data_session_id["session_id"]
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    subpackage_name = workflow_state["subpackage_name"]
    subpackage_names = [
        get_subpackage_information(subpackage).name for subpackage in list_subpackages
    ]
    subpackage_instances = [
        get_subpackage_information(subpackage) for subpackage in list_subpackages
    ]
    dict_subpackage_name_subpackage_instance = dict(
        zip(subpackage_names, subpackage_instances)
    )
    subpackage_instance = dict_subpackage_name_subpackage_instance[subpackage_name]

    UPLOAD_DIRECTORY = get_upload_directory(session_id)
    bulk_modulus = -1
    if subpackage_instance.use_template_geometry:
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
    state = load_content_from_db("state.json", session_id)
    if state is None:
        state = {"istep": 0, "active learning goal": []}
    istep = state["istep"]

    df_calculated = load_df_from_db(f"calculated_materials_feature_run.csv", session_id)
    df_candidate = load_df_from_db(f"candidate_materials_feature_run.csv", session_id)
    set_calculated = set(df_calculated.material)
    set_candidate = set(df_candidate.material)
    set_candidate = set_candidate - set_calculated
    df_candidate = df_candidate[df_candidate["material"].isin(set_candidate)]
    df_candidate = df_candidate.reset_index(drop=True)

    lines_geometry = []
    if n_clicks != 0 and len(df_candidate.index) > 0:
        workflow_state["state"] = "acquisition_run"
        save_content_in_db(workflow_state, "workflow_state.json", session_id)

        sisso_setting = load_content_from_db("sisso_run.json", session_id)
        prop_column = sisso_setting["prop_label"]
        X_train, y_train = (
            df_calculated[sisso_setting["feature_columns"]],
            df_calculated[prop_column],
        )
        X_test = df_candidate[sisso_setting["feature_columns"]]
        if subpackage_instance.acquisition_max:
            current_best = np.max(y_train)
        else:
            current_best = np.min(y_train)
        model_kwargs = sisso_setting.copy()
        model_kwargs["n_bootstrap"] = 10
        model_kwargs["workdir"] = os.path.join(
            UPLOAD_DIRECTORY, "sisso_active_learning_folder"
        )
        model_kwargs["iter_no"] = istep
        if acquisition_strategy == "Random":
            next_idx = np.random.randint(df_candidate.shape[0])
            df_pick = df_candidate.iloc[next_idx]
        else:
            mean_pred, unct = sisso_ensemble(X_train, y_train, X_test, model_kwargs)
            create_targz(
                os.path.join(model_kwargs["workdir"], f"iter_{istep}"),
                os.path.join(model_kwargs["workdir"], f"iter_{istep}.tar.gz"),
            )
            save_gz_as_bson(
                os.path.join(model_kwargs["workdir"], f"iter_{istep}.tar.gz"),
                istep,
                "sisso_fit",
                session_id,
            )
            models_ensemble_text = []
            for i in range(model_kwargs["n_bootstrap"]):
                f = open(
                    os.path.join(
                        *[
                            model_kwargs["workdir"],
                            f"iter_{model_kwargs['iter_no']}",
                            f"bs_{i}",
                            "models",
                            f"train_dim_{model_kwargs['desc_dim']}_model_0.dat",
                        ]
                    )
                )
                data = f.readlines()
                models_ensemble_text.append(data)
            save_content_in_db(
                models_ensemble_text, f"models_ensemble_text_{istep}.json", session_id
            )
            if subpackage_instance.acquisition_max:
                acq = AcquisitionFunction(mean_pred, unct, current_best, maximize=True)
            else:
                acq = AcquisitionFunction(
                    -mean_pred, unct, -current_best, maximize=False
                )
            method = getattr(acq, acquisition_strategy)
            # Determine epsilon based on acquisition strategy
            if acquisition_strategy == "MLI":
                scores = method(subpackage_instance.MLI_range)
            elif acquisition_strategy == "EI":
                scores = method(exploration_param)  # Use user-defined parameter
            elif acquisition_strategy == "PI":
                scores = method(0.01)  # PI doesn't use exploration param, keep fixed
            elif acquisition_strategy in ["LCB", "UCB"]:
                scores = method(exploration_param)  # Use user-defined parameter
            else:
                scores = method(
                    exploration_param
                )  # Use user-defined parameter as fallback

            max_uncertainty = get_max_uncertainty(
                y_train, subpackage_instance.max_uncertainty
            )
            scores = exclude_uncertain_candidates(scores, unct, max_uncertainty)
            next_idx = np.nanargmax(scores)
            df_pick = df_candidate.iloc[next_idx]
        save_content_in_db(df_pick["material"], "df_pick_material.json", session_id)

        input_dict = {}
        atoms = None
        if subpackage_instance.use_template_geometry:
            for template_atom in template_atoms:
                atom = df_pick[template_atom]
                input_dict[template_atom] = atom
            lines_geometry = instantiation_from_template(lines_template, input_dict)
            aims_workdir = os.path.join(UPLOAD_DIRECTORY, f"fhiaims_folder/{istep}")
            os.makedirs(aims_workdir, exist_ok=True)
            with open(aims_workdir + "/geometry.in", "w") as f:
                for line in lines_geometry:
                    f.write(f"{line}")
            atoms = ase.io.read(aims_workdir + "/geometry.in", format="aims")
        workflow_state["state"] = "FHIaims_run"
        save_content_in_db(workflow_state, "workflow_state.json", session_id)
        if calculation_method == "FHI-aims Workflow":
            formula = None
            if "formula" in df_pick:
                formula = df_pick["formula"]
            flow = subpackage_instance.query_new_material_submit_flow(
                atoms=atoms,
                formula=formula,
                directory=UPLOAD_DIRECTORY,
                session_id=session_id,
            )
            state_job_info = {
                "job_names": [job.name for job in flow.jobs],
                "job_uuids": [job.uuid for job in flow.jobs],
            }
            save_content_in_db(state_job_info, "job_state.json", session_id)
            bulk_modulus = subpackage_instance.query_new_material_output(
                flow=flow,
                formula=formula,
                directory=UPLOAD_DIRECTORY,
                session_id=session_id,
            )
            aims_outputdir = os.path.join(
                UPLOAD_DIRECTORY, f"fhiaims_output_folder/{istep}"
            )
            copy_jobflow_aims_file(state_job_info, aims_outputdir)
            for jobtype in os.listdir(aims_outputdir):
                filepath = os.path.join(aims_outputdir, jobtype)
                filepath = os.path.join(filepath, "aims.out.gz")
                save_gz_as_bson(filepath, istep, jobtype, session_id)
            if not "n_aims_calculations" in workflow_state:
                workflow_state["n_aims_calculations"] = 0
            workflow_state["n_aims_calculations"] += 1
            save_content_in_db(workflow_state, "workflow_state.json", session_id)
            df_pick.loc[prop_column] = bulk_modulus
        else:  # calculation_method == "Copy"
            bulk_modulus = df_pick[prop_column]
        df_pick = df_pick.loc[:]
        df_pick["acquisition_strategy"] = acquisition_strategy
        df_pick["active_learning_iteration"] = istep

        # Reorder columns to put active_learning_iteration right after target property
        # and acquisition_strategy right after that
        columns = df_pick.index.tolist()

        # Remove the new columns from their current positions (if they exist)
        if "active_learning_iteration" in columns:
            columns.remove("active_learning_iteration")
        if "acquisition_strategy" in columns:
            columns.remove("acquisition_strategy")

        prop_index = columns.index(prop_column)

        # Insert them in the desired positions
        columns.insert(prop_index + 1, "active_learning_iteration")
        columns.insert(prop_index + 2, "acquisition_strategy")

        # Reorder df_pick according to new column order
        df_pick = df_pick.reindex(columns)

        df_calculated = pd.concat([df_calculated, df_pick.to_frame().T])

        df_candidate = df_candidate.drop(next_idx)

        sisso = SISSORegressor(
            allowed_ops=sisso_setting["opset"],
            n_dim=sisso_setting["desc_dim"],
            max_rung=sisso_setting["max_rung"],
            n_sis_select=sisso_setting["n_sis_select"],
            n_residual=sisso_setting["n_residual"],
        )
        UPLOAD_DIRECTORY = get_upload_directory(session_id)
        sisso.workdir = os.path.join(
            UPLOAD_DIRECTORY, f"sisso_active_learning_folder/test_{istep}"
        )
        primary_features = sisso_setting["feature_columns"]
        if os.path.exists(sisso.workdir):
            shutil.rmtree(sisso.workdir)
        sisso.clean_workdir = False
        target_property = sisso_setting["prop_label"]
        X_train = df_calculated[primary_features]
        y_train = df_calculated[target_property].rename("Ref value")
        sisso.fit(X_train, y_train)
        model = load_model(
            sisso.workdir + f"/models/train_dim_{sisso_setting['desc_dim']}_model_0.dat"
        )
        output_text = f"""
### SISSO Model Report

Model : c0 + c1 \\* descriptor1 + c2 \\* descriptor2

descriptor1 : {model.feats[0].expr}

descriptor2 : {model.feats[1].expr}

c0 = {model.coefs[0][-1]:.2g}, c1 = {model.coefs[0][0]:.2g}, c2 = {model.coefs[0][1]:.2g}

R2 : {round(model.r2,2)}

RMSE : {round(model.rmse,2)}

         """
        save_content_in_db(output_text, f"text_test_sisso_{istep}.json", session_id)
        y_model = pd.Series(model.eval_many(X_train), index=X_train.index).rename(
            "SISSO value"
        )
        df_sisso = pd.concat([y_train, y_model], axis=1)
        save_df_in_db(df_sisso, f"df_test_sisso_{istep}.json", session_id)

        istep += 1

        # Reorder df_calculated columns to match the desired structure
        columns = df_calculated.columns.tolist()

        # Remove the tracking columns if they exist
        if "active_learning_iteration" in columns:
            columns.remove("active_learning_iteration")
        if "acquisition_strategy" in columns:
            columns.remove("acquisition_strategy")

        prop_index = columns.index(prop_column)

        # Insert them in the desired positions
        columns.insert(prop_index + 1, "active_learning_iteration")
        columns.insert(prop_index + 2, "acquisition_strategy")

        # Reorder df_calculated
        df_calculated = df_calculated[columns]

        save_df_in_db(
            df_calculated, f"calculated_materials_feature_run.csv", session_id
        )
        save_df_in_db(df_candidate, f"candidate_materials_feature_run.csv", session_id)
        state["istep"] = istep
        state["acquisition_strategy"] = acquisition_strategy
        state["active learning goal"].append(
            subpackage_instance.update_active_learning_goal(
                state["active learning goal"], df_calculated[prop_column], bulk_modulus
            )
        )
        save_content_in_db(state, "state.json", session_id)

        workflow_state["state"] = "FHIaims_finish"
        save_content_in_db(workflow_state, "workflow_state.json", session_id)
    return no_update


@callback(
    Output("output-data", "children"),
    Output("textarea-geometry-output", "children"),
    Output("textarea-job-status-output", "children"),
    Output("next_material_button", "disabled"),
    Output("next_material_button", "children"),
    Input("check-job-status-interval-component", "n_intervals"),
    State("store_session_id", "data"),
)
def update_job_status(n, data_session_id):
    session_id = data_session_id["session_id"]
    workflow_state = load_content_from_db("workflow_state.json", session_id)
    subpackage_name = workflow_state["subpackage_name"]
    subpackage_names = [
        get_subpackage_information(subpackage).name for subpackage in list_subpackages
    ]
    subpackage_instances = [
        get_subpackage_information(subpackage) for subpackage in list_subpackages
    ]
    dict_subpackage_name_subpackage_instance = dict(
        zip(subpackage_names, subpackage_instances)
    )
    subpackage_instance = dict_subpackage_name_subpackage_instance[subpackage_name]
    button_disabled = True
    button_txt = [dbc.Spinner(size="sm"), "Waiting ..."]
    job_state_str = ""
    if workflow_state is None:
        job_state_str = "Not yet ready for active learning. Please finish testing the sisso settings in the featurizing step."
        return (
            html.Div(
                dcc.Markdown(
                    job_state_str,
                    style={"textAlign": "center"},
                ),
            ),
            "",
            "",
            True,
            "next material",
        )
    elif workflow_state["state"] in ["test_sisso_finish", "FHIaims_finish"]:
        button_disabled = False
        button_txt = "next material"
    elif workflow_state["state"] == "acquisition_run":
        button_txt = [dbc.Spinner(size="sm"), "Acquisition running..."]
    elif workflow_state["state"] == "FHIaims_run":
        button_txt = [dbc.Spinner(size="sm"), "Simulation running..."]
    else:
        job_state_str = "Not yet ready for active learning. Please finish testing the sisso settings in the featurizing step."
        return (
            html.Div(
                dcc.Markdown(
                    job_state_str,
                    style={"textAlign": "center"},
                ),
            ),
            "",
            "",
            True,
            "next material",
        )

    material_str = load_content_from_db("df_pick_material.json", session_id)
    if material_str is None:
        material_str = "Not yet started active learning"
    else:
        material_str = "The material we are working on: " + material_str
    error = get_step_error(workflow_state, "active_learning")
    if error:
        material_str = [
            dbc.Alert(
                f"The last iteration of the active learning has failed. {error}",
                color="danger",
            ),
            material_str,
        ]
    job_state_info = load_content_from_db("job_state.json", session_id)
    if not "n_aims_calculations" in workflow_state:
        workflow_state["n_aims_calculations"] = 0
    job_state_str = f"In this session, we have finished {workflow_state['n_aims_calculations']} FHI-aims EOS calculations\n"
    if (not job_state_info is None) and workflow_state["state"] == "FHIaims_run":
        job_state_str += "The status of current FHI-aims EOS calculation.\n"
        job_state_str += str_jobflow_status(job_state_info)
    state = load_content_from_db("state.json", session_id)
    if state is None:
        state = {"istep": 0, "active learning goal": []}
    istep = state["istep"]
    df_calculated = load_df_from_db(f"calculated_materials_feature_run.csv", session_id)
    df_candidate = load_df_from_db(f"candidate_materials_feature_run.csv", session_id)

    # Save original dataset
    df_calculated_with_category = df_calculated.copy()
    df_calculated_with_category["source"] = df_calculated_with_category[
        "active_learning_iteration"
    ].apply(lambda x: "Original Dataset" if x < 0 else "Active Learning")

    datatable_calculated = dag.AgGrid(
        id="datatable-calculated",
        rowData=df_calculated.to_dict("records"),
        columnDefs=[{"field": colname} for colname in df_calculated.columns],
    )
    datatable_candidate = dag.AgGrid(
        id="datatable-candidate",
        rowData=df_candidate.to_dict("records"),
        columnDefs=[{"field": colname} for colname in df_candidate.columns],
    )
    sisso_setting = load_content_from_db("sisso_run.json", session_id)
    prop_column = sisso_setting["prop_label"]
    UPLOAD_DIRECTORY = get_upload_directory(session_id)
    if istep == 0:
        sisso_workdir = os.path.join(
            UPLOAD_DIRECTORY, f"sisso_active_learning_folder/test"
        )
        output_text = load_content_from_db(f"text_test_sisso.json", session_id)
        df_sisso = load_df_from_db(f"df_test_sisso.json", session_id)
    else:
        sisso_workdir = os.path.join(
            UPLOAD_DIRECTORY, f"sisso_active_learning_folder/test_{istep-1}"
        )
        output_text = load_content_from_db(
            f"text_test_sisso_{istep-1}.json", session_id
        )
        df_sisso = load_df_from_db(f"df_test_sisso_{istep-1}.json", session_id)
    model = load_model(sisso_workdir + f"/models/train_dim_2_model_0.dat")
    text1 = subpackage_instance.plot_texts["text1"]
    text2 = subpackage_instance.plot_texts["text2"]
    text3 = subpackage_instance.plot_texts["text3"]
    return (
        html.Div(
            dbc.Container(
                [
                    dbc.Row(
                        [
                            dbc.Col(
                                [
                                    dbc.Button(
                                        id="helper-pg40_hist_bulk_modulus",
                                        className="bi bi-info-circle py-0 px-1",
                                        style={"margin-left": "5px"},
                                    ),
                                    dbc.Popover(
                                        dbc.PopoverBody(
                                            dcc.Markdown(
                                                """
A visual representation showing the distribution of target values across all evaluated materials in the **Calculated Space**.
                                     """
                                            ),
                                        ),
                                        target="helper-pg40_hist_bulk_modulus",
                                        trigger="click",
                                    ),
                                    dcc.Markdown(
                                        text1,
                                        style={"textAlign": "center"},
                                    ),
                                    dcc.Graph(
                                        id="hist-fig",
                                        figure=px.histogram(
                                            df_calculated_with_category,
                                            x=prop_column,
                                            color="source",
                                            category_orders={
                                                "source": [
                                                    "Original Dataset",
                                                    "Active Learning",
                                                ]
                                            },
                                        ),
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
                                    dbc.Button(
                                        id="helper-pg40_max_bulk_modulus",
                                        className="bi bi-info-circle py-0 px-1",
                                        style={"margin-left": "5px"},
                                    ),
                                    dbc.Popover(
                                        dbc.PopoverBody(
                                            dcc.Markdown(
                                                """
The number of materials that have reached the target property value during the current active learning process.
                                     """
                                            ),
                                        ),
                                        target="helper-pg40_max_bulk_modulus",
                                        trigger="click",
                                    ),
                                    dcc.Markdown(
                                        text2,
                                        style={"textAlign": "center"},
                                    ),
                                    dcc.Graph(
                                        id="line-fig",
                                        figure=px.line(
                                            state["active learning goal"],
                                            labels={
                                                "index": "Active Explore Iteration",
                                                "value": text3,
                                            },
                                        ),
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
                    dbc.Row(
                        [
                            dbc.Col(
                                [
                                    dbc.Button(
                                        id="helper-pg40_calculated_materials",
                                        className="bi bi-info-circle py-0 px-1",
                                        style={"margin-left": "5px"},
                                    ),
                                    dbc.Popover(
                                        dbc.PopoverBody(
                                            dcc.Markdown(
                                                """
The **Calculated Space** contains all materials whose target properties have been evaluated using the **Calculation Method**. Once a material's property is determined, it is moved from the **Candidate Space** to the **Calculated Space**, enriching the dataset and supporting the training and refinement of SISSO models for enhanced materials discovery.

The spreadsheet is **interactive**—simply click on any column header to sort the materials accordingly.
                                     """
                                            ),
                                        ),
                                        target="helper-pg40_calculated_materials",
                                        trigger="click",
                                    ),
                                    dcc.Markdown(
                                        f"## Calculated Materials\n number of materials: {len(df_calculated.index)}",
                                        style={"textAlign": "center"},
                                    ),
                                    html.Div(datatable_calculated),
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
                                    dbc.Button(
                                        id="helper-pg40_candidate_materials",
                                        className="bi bi-info-circle py-0 px-1",
                                        style={"margin-left": "5px"},
                                    ),
                                    dbc.Popover(
                                        dbc.PopoverBody(
                                            dcc.Markdown(
                                                """
The **Candidate Space** comprises all materials with the potential to be selected for evaluation. These materials are considered by the **Acquisition Strategy** to identify the next best candidates for calculating their target properties. As each material is evaluated, it moves from the **Candidate Space** to the **Calculated Space**, enriching the dataset and enhancing the accuracy of future SISSO models.

The spreadsheet is **interactive**—simply click on any column header to sort the materials accordingly.
                                     """
                                            ),
                                        ),
                                        target="helper-pg40_candidate_materials",
                                        trigger="click",
                                    ),
                                    dcc.Markdown(
                                        f"## Candidate Materials\n number of materials: {len(df_candidate.index)}",
                                        style={"textAlign": "center"},
                                    ),
                                    html.Div(datatable_candidate),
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
        ),
        material_str,
        job_state_str,
        button_disabled,
        button_txt,
    )


@callback(
    Output("session_id_output_pg40", "children"),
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
        get_subpackage_information(subpackage).description_md_active_learning
        for subpackage in list_subpackages
    ]
    dict_demo_name_description = dict(zip(demo_names, descriptions))
    if demo_name_in_session_id in dict_demo_name_description:
        return dict_demo_name_description[demo_name_in_session_id]
    return no_update
