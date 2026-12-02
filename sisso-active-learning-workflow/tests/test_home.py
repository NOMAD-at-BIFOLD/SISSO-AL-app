# tests/test_home.py
import importlib
import dash
import pytest
from dash import html

# ----------------------------------------------------------------
# Module‐level patches before importing the home page
# ----------------------------------------------------------------
# Provide dummy asset and relative path functions so get_asset_url calls don't error
dash.get_asset_url = lambda filename: f"/assets/{filename}"
dash.get_relative_path = lambda path: path
# Capture register_page metadata
registered_page = {}
orig_register_page = dash.register_page
# Override register_page to capture keyword args
dash.register_page = lambda *args, **kwargs: registered_page.update(kwargs)

# Import the page module (which will call our patched register_page and use patched get_asset_url)
home = importlib.import_module("sisso_active_learning_workflow.pages.home")

# Restore original register_page
dash.register_page = orig_register_page

# ----------------------------------------------------------------
# Helper to flatten nested Dash components
# ----------------------------------------------------------------
def flatten(components):
    for comp in components:
        yield comp
        children = getattr(comp, "children", None)
        if isinstance(children, (list, tuple)):
            yield from flatten(children)
        elif children is not None:
            yield children

# ----------------------------------------------------------------
# Test page metadata via captured register_page kwargs
# ----------------------------------------------------------------
def test_register_page_metadata():
    assert registered_page.get("path") == "/"
    assert registered_page.get("name") == "Home"
    assert registered_page.get("title") == "Home"
    assert registered_page.get("description") == "The home page of sisso workflow"

# ----------------------------------------------------------------
# Test layout structure and components
# ----------------------------------------------------------------
def test_layout_components_and_properties(monkeypatch):
    # Monkey-patch register_page so reload won't error
    orig_register = dash.register_page
    monkeypatch.setattr(dash, "register_page", lambda *args, **kwargs: None)

    # Reload module so layout picks up our earlier get_asset_url patch
    importlib.reload(home)

    # Restore original register_page
    dash.register_page = orig_register

    layout = home.layout
    assert isinstance(layout, html.Div)

    # Find the Carousel component
    import dash_bootstrap_components as dbc
    carousel = next(
        comp for comp in flatten([layout]) if isinstance(comp, dbc.Carousel)
    )
    assert hasattr(carousel, 'items') and len(carousel.items) == 4
    keys = [item['key'] for item in carousel.items]
    assert keys == ['1', '2', '3', '4']
    srcs = [item['src'] for item in carousel.items]
    assert all(src.startswith('/assets/SISSO_') for src in srcs)

    # Find introductory Markdown and verify text
    from dash import dcc
    markdown_nodes = [comp for comp in flatten([layout]) if isinstance(comp, dcc.Markdown)]
    assert markdown_nodes, "No Markdown component found"
    assert any('Welcome to the Artificial Intelligence Guided Materials Exploration App' in m.children for m in markdown_nodes)
    assert any('Click **Start** to begin your exploration.' in m.children for m in markdown_nodes)

    # Find Start button
    import dash_bootstrap_components as dbc
    buttons = [comp for comp in flatten([layout]) if isinstance(comp, dbc.Button)]
    start_btn = next(btn for btn in buttons if btn.children == 'Start')
    assert start_btn.href == '/start'
    assert not getattr(start_btn, 'disabled', False)
