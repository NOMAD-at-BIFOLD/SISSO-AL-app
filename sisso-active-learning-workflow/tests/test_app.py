import os
import pathlib
import pytest
import flask
import dash

# Import your app creation and callbacks
import sisso_active_learning_workflow.app as appmod
from sisso_active_learning_workflow.app import (
    create_sisso_active_learning_workflow_app,
    print_session_id,
    print_total_time,
)

# --------------------------------------------
# Test the Dash app factory
# --------------------------------------------
def test_create_app_layout_and_config():
    server = flask.Flask(__name__)
    prefix = "/test/"
    app = create_sisso_active_learning_workflow_app(server, prefix)

    # It should be a Dash instance with the correct server and prefix
    assert isinstance(app, dash.Dash)
        # It should be a Dash instance with the correct server
    assert app.server is server

    # Its Flask server url_map should include routes under our prefix
    rules = [rule.rule for rule in app.server.url_map.iter_rules()]
    assert any(r.startswith(prefix) for r in rules), \
        f"No route starting with {prefix} found; got {rules}"

    # The assets of the package should be used, wherever the app is created from
    assets_folder = pathlib.Path(app.config.assets_folder)
    assert assets_folder == pathlib.Path(appmod.__file__).parent / "assets"
    assert (assets_folder / "SISSO_mapping.jpg").is_file()

    # The layout (repr) should contain key component IDs
    layout_str = repr(app.layout)
    assert "store_session_id" in layout_str
    assert "interval-component-app" in layout_str
    assert "output_session_id" in layout_str
    assert "output_timing" in layout_str

# --------------------------------------------
# Test the session‐ID display callback
# --------------------------------------------
@ pytest.mark.parametrize("data, expected", [
    # initial store: no session assigned
    (
        {"session_id": None, "state": "session_id", "upload_finish": False, "featurizing_finish": False, "test_finish": False},
        ("project name:\n\nnot provided", True, True, True, True, False)
    ),
    # after state moves on, session set
    (
        {"session_id": "ABC", "state": "other", "upload_finish": False, "featurizing_finish": False, "test_finish": False},
        ("project name:\n\nABC", False, True, True, True, False)
    ),
    # upload finished
    (
        {"session_id": "ABC", "state": "other", "upload_finish": True, "featurizing_finish": False, "test_finish": False},
        ("project name:\n\nABC", False, False, True, True, False)
    ),
    # featurizing finished
    (
        {"session_id": "ABC", "state": "other", "upload_finish": True, "featurizing_finish": True, "test_finish": False},
        ("project name:\n\nABC", False, False, False, True, False)
    ),
    # active learning finished
    (
        {"session_id": "ABC", "state": "other", "upload_finish": True, "featurizing_finish": True, "test_finish": True},
        ("project name:\n\nABC", False, False, False, False, False)
    ),
])
def test_print_session_id(data, expected):
    result = print_session_id(data)
    assert result == expected

# --------------------------------------------
# Test the total‐time callback
# --------------------------------------------
def test_print_total_time_format(monkeypatch):
    # Monkeypatch the imported helper to return a known value
    import sisso_active_learning_workflow.app as appmod
    monkeypatch.setattr(appmod, 'get_total_compute_time_hours', lambda: 12.3456)

    output = print_total_time(n=5)
    assert isinstance(output, str)
    assert "Total time (hrs) already used across all the calculations: 12.35" in output


# --------------------------------------------
# Test the command line entry point
# --------------------------------------------
@pytest.mark.parametrize(
    "argv, host, port",
    [
        ([], "127.0.0.1", 8054),
        (["--port", "8080"], "127.0.0.1", 8080),
        (["--host", "0.0.0.0", "--port", "9000"], "0.0.0.0", 9000),
    ],
)
def test_main_runs_server_with_options(monkeypatch, argv, host, port):
    calls = []
    monkeypatch.setattr(appmod.app, "run", lambda **kwargs: calls.append(kwargs))

    appmod.main(argv)

    assert calls == [{"debug": False, "host": host, "port": port}]


def test_main_rejects_invalid_port(monkeypatch):
    monkeypatch.setattr(appmod.app, "run", lambda **kwargs: None)
    with pytest.raises(SystemExit):
        appmod.main(["--port", "not-a-port"])
