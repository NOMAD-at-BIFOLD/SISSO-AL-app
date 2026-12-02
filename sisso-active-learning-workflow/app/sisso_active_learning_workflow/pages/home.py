# --------------------------------------------
# Home Page Layout for SISSO Active Learning Web App
# --------------------------------------------

import dash
from dash import dcc, html
import dash_bootstrap_components as dbc
from pathlib import Path

# --------------------------------------------
# Register this page with Dash's multi-page system
# --------------------------------------------
# To create meta tag for each page, define the title, image, and description.
dash.register_page(
    __name__,
    order=0,  # position of the page in the navigation
    path="/",  # '/' is home page and it represents the url
    name="Home",  # name of page, commonly used as name of link
    title="Home",  # title that appears on browser's tab
    description="The home page of sisso workflow",
)

homedir=Path(__file__).parent.parent

# --------------------------------------------
# Define page layout: Image carousel + intro + Start button
# --------------------------------------------

layout = html.Div(
    [
        dbc.Container([
        dbc.Row([
             dbc.Col([
                 dbc.Carousel(
                     items=[
                         {"key": "1", "src":  dash.get_asset_url("SISSO_materials_genes.jpg"), "img_style":{"max-width":"1000px"}},
                         {"key": "2", "src":  dash.get_asset_url("SISSO_mapping.jpg"),  "img_style":{"max-width":"1000px"}},
                         {"key": "3", "src":  dash.get_asset_url("SISSO_reduce_calculations.jpg"),  "img_style":{"max-width":"1000px"}},
                         {"key": "4", "src":  dash.get_asset_url("SISSO_active_learning.jpg"), "img_style":{"max-width":"1000px"}},
                     ],
                     controls=True,
                     indicators=False,
                     interval=5000,
                     ride="carousel",
                     variant="dark",
                 )
             ], width=12)
        ], justify="start"),
        dbc.Row([
            dbc.Col([
                dcc.Markdown("""
### **Welcome to the Artificial Intelligence Guided Materials Exploration App**

This app guides you through an artificial intelligence tool designed to actively explore the materials space by identifying material genes and creating a materials property map. This process helps reduce expensive computational costs and accelerates product development. Click **Start** to begin your exploration.
                """)

            ])

        ]),
        dbc.Row([
             dbc.Col([
                dbc.Button("Start", href=dash.get_relative_path("/start"))
             ]),
        ], justify="center"),
        ]),
    ]
)