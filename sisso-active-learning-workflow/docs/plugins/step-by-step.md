# Step by step

This page creates a plugin for a target property called `my_property`, measured in eV.
The plugin works with precalculated data (the **Copy** calculation method); the
calculation of the property with FHI-aims is added in
[Writing the workflow](workflow.md).

A complete minimal plugin, which is used by the tests of the application, can be found in
the `tests/e2e/plugins` folder of the repository.

## 1. Create the folders

```bash
mkdir -p my-plugin/src/sisso_active_learning_workflow_modules/module_my_property/assets/example
cd my-plugin
```

The name of the plugin folder, `module_my_property`, has to be a valid name of a Python
module and unique among the installed plugins. Do not create an `__init__.py` file in
`sisso_active_learning_workflow_modules`.

## 2. Write `pyproject.toml`

```toml
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "sisso-al-module-my-property"
version = "0.1.0"
dependencies = ["sisso-active-learning-workflow"]

[tool.setuptools.packages.find]
where = ["src"]
namespaces = true

[tool.setuptools.package-data]
sisso_active_learning_workflow_modules = [
    "module_my_property/assets/*",
    "module_my_property/assets/example/*",
]
```

`namespaces = true` makes `setuptools` find the package without an `__init__.py` file,
and the `package-data` section includes the example files into the package.

## 3. Prepare the example files

Put the three files described in [Input files](../usage/input-files.md) into
`assets/example`:

* `existing_results.csv` with the columns `material`, the template atoms,
  `my_property (eV)` and the features;
* `candidate_space.csv` with the same columns;
* `template.geometry.in`.

and pack them into the archive that is offered by the **download example** button:

```bash
cd src/sisso_active_learning_workflow_modules/module_my_property/assets
tar -czf example.tar.gz example
```

## 4. Write `information.py`

```python
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from sisso_active_learning_workflow.helper.helper_mongodb import (
    save_content_in_db,
    save_df_in_db,
)
from sisso_active_learning_workflow.helper.sisso_subpackages import (
    SISSOSubPackage,
    encode_file_to_base64,
    save_file,
)

EXAMPLE = Path(__file__).parent / "assets" / "example"


@dataclass
class SISSOSubPackage_thismodule(SISSOSubPackage):
    def auto_load_demo_example(self, session_id):
        """Upload the example files into a demo project."""
        df1 = pd.read_csv(EXAMPLE / "existing_results.csv")
        save_df_in_db(df1, "calculated_materials_0.csv", session_id)
        df2 = pd.read_csv(EXAMPLE / "candidate_space.csv")
        save_df_in_db(df2, "candidate_materials_0.csv", session_id)
        content3 = "data:application/octet-stream;base64," + encode_file_to_base64(
            EXAMPLE / "template.geometry.in"
        )
        save_file(content3, "template.geometry.in", session_id)
        save_content_in_db(content3, "template.geometry.in", session_id)
        return df1, df2, content3, content3, "template.geometry.in"

    def update_active_learning_goal(self, list_goals, all_values, this_value):
        """Count the acquired materials with the property above 5 eV."""
        found = 1 if this_value > 5.0 else 0
        return found if len(list_goals) == 0 else list_goals[-1] + found


information = SISSOSubPackage_thismodule(
    name="My Property",
    demo_name="demo-session-my-property",
    target_name="my_property (eV)",
    description="",
    input_demo_session_label="Actively Search Materials with Large My Property.",
    description_md_1="* **Actively Search Materials with Large My Property**",
    description_md_upload="##### **Demo Session: My Property**\nThe data is preloaded.",
    description_md_featurizing="##### **Demo Session: My Property**\nSelect the features.",
    default_atomic_features_list=["atomic_ea", "atomic_ip"],
    default_preload_user_provided_features_list=["r_sA", "r_sB"],
    description_md_model_training="##### **Demo Session: My Property**\nTrain the model.",
    description_md_active_learning="##### **Demo Session: My Property**\nAcquire materials.",
    example_path=Path(__file__).parent / "assets" / "example.tar.gz",
    use_template_geometry=True,
    acquisition_max=True,
    MLI_range=[5.0, 100.0],
    plot_texts={
        "text1": "## Histogram of My Property",
        "text2": "## Number of Materials Found",
        "text3": "Number of Materials with My Property above 5 eV",
    },
)
```

All the fields and methods are described in the [Reference](reference.md).

## 5. Install and try

Install the plugin into the environment of the application and restart the application:

```bash
pip install ./my-plugin
sisso-app
```

The demo project of the plugin appears in the **Demo Project** list of the **Start** page,
and **My Property** in the **Type of Project** list. Load the demo and go through the
[walkthrough](../usage/walkthrough.md) with the **Copy** calculation method.

!!! tip

    While developing the plugin, install it in the editable mode, `pip install -e ./my-plugin`.
    The application has to be restarted to pick up the changes.
