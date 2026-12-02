# Code layout

```text
sisso-active-learning-workflow/
├── app/                                  # the Python package
│   ├── pyproject.toml
│   └── sisso_active_learning_workflow/
│       ├── app.py                        # the application and the command line
│       ├── assets/                       # images and the style sheet
│       ├── helper/                       # everything that is not a page
│       └── pages/                        # one module per page
├── ci/check_package.py                   # the check of the installed package
├── docs/                                 # this documentation
├── tests/                                # unit tests
│   └── e2e/                              # end-to-end tests and their plugin
├── mkdocs.yml
└── .gitlab-ci.yml
```

## `app.py`

`create_sisso_active_learning_workflow_app(server, routes_pathname_prefix)` creates the
Dash application on a given Flask server: the header, the navigation with a link per
page, the name of the project and the total computing time. The module creates the
application on its own Flask server (`server`) under the `/dash/` prefix, and defines
`main()`, the entry point of the `sisso-app` command.

The state of the session is kept in the browser, in the `store_session_id` store: the
name of the project and the flags that enable the links of the navigation. All the other
data is in the database.

## Pages

Each module in `pages/` registers one page with `dash.register_page` and defines its
layout and callbacks. The `order` argument gives the position of the page in the
navigation.

| Module               | Page            | Order |
|----------------------|-----------------|-------|
| `home.py`            | Home            | 0     |
| `start.py`           | Start           | 5     |
| `upload.py`          | Upload          | 10    |
| `featurizing.py`     | Featurizing     | 30    |
| `model_training.py`  | Model Training  | 35    |
| `active_learning.py` | Active Learning | 40    |
| `downloads.py`       | Downloads       | 50    |

The long-running steps (adding the features, training the model, an iteration of the
active learning) are [background callbacks](https://dash.plotly.com/background-callbacks).
They save their progress in the `workflow_state.json` document of the project, and
the pages poll this state with `dcc.Interval` components to update themselves.

## Helpers

| Module                         | Contents                                                                        |
|--------------------------------|---------------------------------------------------------------------------------|
| `settings.py`                  | the settings of the application; `helper.SETTINGS` is the instance in use       |
| `helper_sessions.py`           | the validation of the project names and the folders of the projects             |
| `helper_mongodb.py`            | saving and loading the data of the projects in MongoDB, the archives for download, the total computing time |
| `helper_workflow_state.py`     | setting the project back and recording the error if a long-running step fails   |
| `helper_jobflow.py`            | the jobflow-remote project, job controller and job store of the application     |
| `helper_atomate2_eos.py`       | the states of the jobs of a flow, fetching the FHI-aims output files            |
| `helper.py`                    | the ensemble of SISSO models and the acquisition functions                      |
| `sisso.py`                     | the optional import of SISSO++                                                  |
| `atomic_features.py`           | the predefined atomic features; the data is in `data/atomic_features/`          |
| `helper_sisso_subpackages.py`  | the discovery of the plugins                                                    |
| `sisso_subpackages.py`         | `SISSOSubPackage`, the base class of the plugins, and the functions for the uploaded files |

## The data of a project

The documents of a project are stored in the `running-data` collection of the database,
identified by the name of the project (`session_id`) and the name of the document.

| Document                                   | Contents                                                      |
|--------------------------------------------|---------------------------------------------------------------|
| `workflow_state.json`                      | the step the project is in, the target property, the plugin   |
| `calculated_materials_0.csv`, `candidate_materials_0.csv` | the uploaded spreadsheets                      |
| `template.geometry.in`                     | the structural template                                       |
| `atomic_features_list.json`, `user_provided_features_list.json` | the selected features                    |
| `sisso_run.json`                           | the parameters of SISSO and the primary features              |
| `…_feature_0.csv`                          | the spreadsheets with the features                            |
| `…_feature_run.csv`                        | the current state of the calculated and the candidate materials |
| `state.json`                               | the iteration of the active learning and the list of the goals |
| `text_test_sisso….json`, `df_test_sisso….json` | the reports of the models                                 |

The archives of the SISSO runs and the FHI-aims output files are stored in the same
collection as binary documents, and the structural database in GridFS.
