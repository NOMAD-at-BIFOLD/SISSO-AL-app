# Reference

A plugin defines, in its `information.py` module, an object named `information`: an
instance of a subclass of
`sisso_active_learning_workflow.helper.sisso_subpackages.SISSOSubPackage`.
`SISSOSubPackage` is a dataclass; all of its fields are required, unless they are marked
as optional.

## Fields

### Identification

| Field         | Type  | Where it is used                                                                                   |
|---------------|-------|----------------------------------------------------------------------------------------------------|
| `name`        | `str` | The name of the type of the project in the **Type of Project** list of the **Start** page. It is stored in the project and identifies the plugin of the project. |
| `target_name` | `str` | The name of the target property: the name of its column in the spreadsheets. It has to contain the unit in parentheses, e.g. `bulk_modulus (eV/AA^3)`. |
| `demo_name`   | `str` | The identifier of the demo project. The names of the demo projects are created from it by appending a unique identifier. It can contain only letters, digits, underscores, hyphens and dots. |
| `description` | `str` | Not used at the moment; give an empty string.                                                      |

!!! warning

    `name`, `target_name` and `demo_name` have to be unique among all the installed
    plugins.

### Texts

The texts are Markdown.

| Field                            | Where it is shown                                                              |
|----------------------------------|--------------------------------------------------------------------------------|
| `input_demo_session_label`       | the entry of the demo project in the **Demo Project** list of the **Start** page |
| `description_md_1`               | the description of the demo project in the information popup next to the **Load Demo Project** button; the descriptions of all the plugins are shown as a list, so start it with `* ` |
| `description_md_upload`          | at the top of the **Upload** page of a demo project                            |
| `description_md_featurizing`     | at the top of the **Featurizing** page of a demo project                       |
| `description_md_model_training`  | at the top of the **Model Training** page of a demo project                    |
| `description_md_active_learning` | at the top of the **Active Learning** page of a demo project                   |
| `plot_texts`                     | a dictionary with the texts of the plots of the **Active Learning** page: `text1` is the title of the histogram of the target property, `text2` is the title of the plot of the active learning goal, `text3` is the label of the axis of the goal |

The `description_md_…` texts are shown only in the demo projects. The other projects have
no text at the top of the pages.

### Data and defaults

| Field                                         | Type        | Meaning                                                                                 |
|-----------------------------------------------|-------------|-----------------------------------------------------------------------------------------|
| `example_path`                                | `Path`      | The archive with the example files, sent by the **download example** button of the **Upload** page. |
| `use_template_geometry`                       | `bool`      | `True` if the structures are created from a structural template, `False` if they are taken from a structural database, see [Input files](../usage/input-files.md). |
| `default_atomic_features_list`                | `list[str]` | The [predefined atomic features](../usage/atomic-features.md) selected by default in the **Featurizing** page. |
| `default_preload_user_provided_features_list` | `list[str]` | The columns of the spreadsheets selected by default as user provided features. The columns that are not present in the data are ignored. |

### Active learning

| Field             | Type          | Meaning                                                                                         |
|-------------------|---------------|-------------------------------------------------------------------------------------------------|
| `acquisition_max` | `bool`        | `True` if the materials with a large target property are searched for, `False` if with a small one. |
| `MLI_range`       | `list[float]` | The target window `[x1, x2]` of the MLI [acquisition strategy](../usage/acquisition.md).       |
| `max_uncertainty` | `float`, optional | The largest uncertainty of a prediction, in the units of the target property, for a candidate to be considered by the acquisition strategies. By default it is five standard deviations of the target property of the calculated materials. |

## Methods

The subclass implements four methods, which are called by the application.

### `auto_load_demo_example`

```python
def auto_load_demo_example(self, session_id):
    ...
    return df1, df2, content3, data3, name3
```

Called by the **Upload** page of a demo project to load the example data into the
project `session_id`. The method has to

* save the calculated materials with
  `save_df_in_db(df1, "calculated_materials_0.csv", session_id)`;
* save the candidate materials with
  `save_df_in_db(df2, "candidate_materials_0.csv", session_id)`;
* with a structural template, save it with
  `save_content_in_db(content3, "template.geometry.in", session_id)`, where `content3` is
  the string `"data:application/octet-stream;base64,"` followed by the base64-encoded
  contents of the file (see `encode_file_to_base64`);
* return the two data frames, the content of the structural file twice, and the name
  of the structural file (ending with `geometry.in` or `.db`).

### `update_active_learning_goal`

```python
def update_active_learning_goal(self, list_goals, all_values, this_value):
    ...
    return goal
```

Called after every iteration of the active learning. The returned number is appended to
the list of the goals of the project and shown in the plot of the active learning goal.

| Argument     | Meaning                                                                    |
|--------------|----------------------------------------------------------------------------|
| `list_goals` | the goals returned in the previous iterations (empty in the first one)     |
| `all_values` | the target property of all the calculated materials, including the new one |
| `this_value` | the target property of the material acquired in this iteration             |

For example, the number of the acquired materials with the property above a threshold:

```python
def update_active_learning_goal(self, list_goals, all_values, this_value):
    found = 1 if this_value > 1.35 else 0
    return found if len(list_goals) == 0 else list_goals[-1] + found
```

or the best value found so far, `return max(all_values)`.

### `query_new_material_submit_flow`

```python
def query_new_material_submit_flow(self, atoms=None, formula=None, directory=None, session_id=None):
    ...
    return flow
```

Called when the property of a new material is calculated with the **FHI-aims Workflow**
calculation method. It has to submit the workflow and return the submitted
`jobflow.Flow`; the application uses the names and the identifiers of its jobs to show
their states.

| Argument     | Meaning                                                                                  |
|--------------|------------------------------------------------------------------------------------------|
| `atoms`      | the structure of the material as an `ase.Atoms` object (with a structural template), or `None` |
| `formula`    | the value of the `formula` column of the material, or `None` if there is no such column |
| `directory`  | the folder with the working files of the project                                         |
| `session_id` | the name of the project                                                                  |

### `query_new_material_output`

```python
def query_new_material_output(self, flow=None, formula=None, directory=None, session_id=None):
    ...
    return value
```

Called right after `query_new_material_submit_flow` with the flow it returned. It has to
wait until the workflow is finished, and return the value of the target property of the
material.

Both methods are described with an example in [Writing the workflow](workflow.md).

## Helper functions

These functions of the application are useful in the plugins.

| Function | Module | Purpose |
|----------|--------|---------|
| `save_df_in_db(df, name, session_id)`, `load_df_from_db(name, session_id)` | `helper.helper_mongodb` | save and load a data frame of a project |
| `save_content_in_db(content, name, session_id)`, `load_content_from_db(name, session_id)` | `helper.helper_mongodb` | save and load any JSON-serializable content of a project |
| `save_j_id(j_id)` | `helper.helper_mongodb` | register a submitted flow, so that its run time is added to the total time shown in the application |
| `save_file(content, name, session_id)` | `helper.sisso_subpackages` | decode an uploaded file and write it to the folder of the project |
| `encode_file_to_base64(file_path)` | `helper.sisso_subpackages` | encode a file as it is sent by the upload component |
| `SETTINGS` | `helper` | the [settings](../installation/configuration.md) of the application, e.g. `SETTINGS.JOBFLOW_PROJECT` |

The modules are in the `sisso_active_learning_workflow` package.
