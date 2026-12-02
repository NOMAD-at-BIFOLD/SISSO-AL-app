# --------------------------------------------
# SISSO Active Learning Workflow Dash App
# --------------------------------------------


import argparse
import dash
from dash import html, dcc, callback, Output, Input
import dash_bootstrap_components as dbc
import flask
import pathlib
from sisso_active_learning_workflow.helper import SETTINGS
from sisso_active_learning_workflow.helper.helper_mongodb import (
    get_total_compute_time_hours,
)
from sisso_active_learning_workflow.helper.sisso import (
    SISSOPP_AVAILABLE,
    SISSOPP_MISSING_MESSAGE,
)


# --------------------------------------------
# Main function to construct the Dash app
# --------------------------------------------


def create_sisso_active_learning_workflow_app(server, routes_pathname_prefix):
    """
    Build and return a Dash app with pages, sidebar navigation, and status display.

    Parameters:
        server: Flask server instance for Dash
        routes_pathname_prefix: URL prefix for routing

    Returns:
        A fully configured Dash app instance
    """

    app = dash.Dash(
        server=server,
        use_pages=True,
        pages_folder=pathlib.Path(__file__).parent.resolve() / "pages",
        assets_folder=pathlib.Path(__file__).parent.resolve() / "assets",
        external_stylesheets=[dbc.themes.SPACELAB, dbc.icons.BOOTSTRAP],
        suppress_callback_exceptions=True,
        routes_pathname_prefix=routes_pathname_prefix,
    )

    sidebar = dbc.Nav(
        [
            dbc.NavLink(
                [
                    html.Div(page["name"], className="ms-2"),
                ],
                href=routes_pathname_prefix + page["path"],
                active="exact",
                id="navlink_" + page["name"],
                disabled=True if not page["name"] in ["Home", "Start"] else False,
            )
            for page in dash.page_registry.values()
        ],
        vertical=True,
        pills=True,
        className="bg-light",
    )

    app.layout = dbc.Container(
        [
            dcc.Store(
                id="store_session_id",
                data={
                    "session_id": None,
                    "state": "session_id",
                    "upload_finish": False,
                    "featurizing_finish": False,
                    "test_finish": False,
                },
            ),
            dcc.Interval(
                id="interval-component-app",
                interval=10000,  # in milliseconds
                n_intervals=0,
            ),
            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.Div(
                                "Artificial Intelligence Guided Materials Exploration",
                                style={"fontSize": 50, "textAlign": "center"},
                            ),
                            html.Div(
                                "Finding the relevant materials genes and their quantitative correlation with the property of interest.",
                                style={"fontSize": 20, "textAlign": "center"},
                            ),
                        ]
                    )
                ]
            ),
            html.Hr(),
            dbc.Row(
                dbc.Col(
                    dbc.Alert(
                        dcc.Markdown(SISSOPP_MISSING_MESSAGE),
                        id="alert_sissopp_missing",
                        color="danger",
                        is_open=not SISSOPP_AVAILABLE,
                    )
                )
            ),
            dbc.Row(
                [
                    dbc.Col(
                        [
                            sidebar,
                            dbc.Row(
                                dbc.Col(
                                    dcc.Markdown(id="output_session_id"),
                                    style={"marginTop": 10, "marginBottom": 10},
                                )
                            ),
                            dbc.Row(
                                dbc.Col(
                                    dcc.Markdown(id="output_timing"),
                                    style={"marginTop": 10, "marginBottom": 10},
                                )
                            ),
                            dbc.Row(
                                dbc.Col(
                                    dbc.Button(
                                        "Contact Us",
                                        id="button_contact_us",
                                        href="mailto:aims-coordinators@ms1p.org",
                                    ),
                                    width="auto",
                                ),
                                justify="center",
                                style={"marginTop": 10, "marginBottom": 10},
                            ),
                        ],
                        xs=12,
                        sm=12,
                        md=2,
                        lg=2,
                        xl=2,
                        xxl=2,
                    ),
                    dbc.Col(
                        [dash.page_container], xs=12, sm=12, md=10, lg=10, xl=10, xxl=10
                    ),
                ]
            ),
        ],
        fluid=True,
    )
    return app


# --------------------------------------------
# Callback: Session state display & navigation enablement
# --------------------------------------------


@callback(
    Output("output_session_id", "children"),
    Output("navlink_Upload", "disabled"),
    Output("navlink_Featurizing", "disabled"),
    Output("navlink_Model Training", "disabled"),
    Output("navlink_Active Learning", "disabled"),
    Output("navlink_Downloads", "disabled"),
    Input("store_session_id", "data"),
    prevent_initial_call=False,
)
def print_session_id(data):
    disable_upload = True
    disable_featurizing = True
    disable_model_training = True
    disable_active_learning = True
    disable_downloads = True
    session_id = None
    state = "session_id"
    upload_finish = False
    featurizing_finish = False
    test_finish = False
    if data is not None:
        session_id = data["session_id"]
        state = data["state"]
        upload_finish = data["upload_finish"]
        featurizing_finish = data["featurizing_finish"]
        test_finish = data["test_finish"]
        disable_downloads = False
    if session_id is None:
        session_id = "not provided"
    if state != "session_id":
        disable_upload = False
    if upload_finish:
        disable_featurizing = False
    if test_finish:
        disable_active_learning = False
    if featurizing_finish:
        disable_model_training = False
    return (
        "project name:\n\n" + str(session_id),
        disable_upload,
        disable_featurizing,
        disable_model_training,
        disable_active_learning,
        disable_downloads,
    )


# --------------------------------------------
# Callback: Display updated total compute time
# --------------------------------------------


@callback(
    Output("output_timing", "children"),
    Input("interval-component-app", "n_intervals"),
    prevent_initial_call=False,
)
def print_total_time(n):
    return f"Total time (hrs) already used across all the calculations: {get_total_compute_time_hours():.2f}"


server = flask.Flask(__name__)


@server.route("/")
def home():
    return "The SISSO active learning workflow."


app = create_sisso_active_learning_workflow_app(server, "/dash/")


# --------------------------------------------
# Entrypoint: Standalone dev/testing server
# --------------------------------------------

def main(argv=None):
    """
    Run the app with the development server.

    Parameters:
        argv: Command line arguments (defaults to sys.argv[1:])
    """
    parser = argparse.ArgumentParser(
        description="Run the SISSO active learning workflow web application."
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="host name or IP address to listen on (default: %(default)s)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8054,
        help="port to listen on (default: %(default)s)",
    )
    args = parser.parse_args(argv)
    app.run(debug=SETTINGS.DEBUG, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
