# Walkthrough

This page goes through the pages of the application in the order they are used. The
screenshots are taken with a demo project.

## Start

![The Start page](../assets/screenshots/start.png)

There are three ways to open a project:

Demo project
:   Select one of the demo projects and click **Load Demo Project**. A demo project is
    a new project with the example data of a plugin already uploaded and reasonable
    choices preselected in every step, so that you can go through the whole workflow by
    clicking the buttons. Each time a demo is loaded, a new project is created; its name
    is the name of the demo with a unique identifier appended.

New project
:   Select the **Type of Project** (the target property), enter a **Project Name** and
    click **New Project**. The application tells you if the name is already in use or
    is not a valid name.

Existing project
:   Enter the name of the project and click **Load Project**. The application tells you
    whether a project with this name exists.

After a project is opened, the application goes to the **Upload** page, and the name
of the project is shown below the navigation. Take a note of it to be able to come
back to the project.

## Upload

![The Upload page of a demo project](../assets/screenshots/upload.png)

Three files are needed, see [Input files](input-files.md) for their formats:

1. the spreadsheet with the **existing results** – the calculated materials with their
   target property;
2. the spreadsheet with the **candidate space** – the materials to explore;
3. the **structural template** (or a structural database), from which the structures of
   the materials are created.

Drop a file into the corresponding field, or click the field to select a file. Below the
fields the application reports what it has found in each of the files. Materials that are
present in both spreadsheets are removed from the candidate space.

When all three files are uploaded, the **Next** button is enabled.

In a demo project the files of the example are uploaded automatically and the upload
fields are disabled. The **download example** button gives you the example files of the
plugin – a good starting point for preparing your own files.

!!! note

    The files of a project can not be replaced after the features are selected. To work
    on another dataset, create a new project.

## Featurizing

![The Featurizing page](../assets/screenshots/featurizing.png)

SISSO builds its models from *primary features* – the properties of the materials that the
target property may depend on. They are selected in two tables:

User Provided Features
:   All the columns of the uploaded spreadsheets, except for the name of the material,
    the template atoms and the target property.

Predefined Atomic Features
:   Properties of the free atoms calculated with FHI-aims, see
    [Predefined atomic features](atomic-features.md). For each selected feature, a column
    is added for every template atom of the structure: selecting `atomic_ea` for
    a template with the atoms `[A]` and `[B]` gives the features `A_atomic_ea` and
    `B_atomic_ea`.

Tick the features and click **Select Features and Continue**. The features are added to
the data, and the application goes to the **Model Training** page.

!!! note

    At most 20 primary features can be selected (counting the atomic features once per
    template atom), to keep the training of the SISSO models fast.

## Model Training

![The Model Training page](../assets/screenshots/model-training.png)

The page lists the selected primary features. **Show SISSO parameters** opens the
parameters of the model:

| Parameter      | Range  | Default | Meaning                                                              |
|----------------|--------|---------|----------------------------------------------------------------------|
| `desc_dim`     | 2      | 2       | dimension of the descriptor: the number of terms of the model        |
| `n_sis_select` | 1–1000 | 100     | number of features kept by the screening (SIS) step per dimension    |
| `max_rung`     | 1–2    | 2       | how many times the operators are applied to build new features       |
| `n_residual`   | 1–50   | 10      | number of residuals used in the screening for the next dimension     |
| `opset`        |        | all     | mathematical operators used to combine the features                  |

They are the input parameters of SISSO++ with the same names, described in the
[SISSO++ documentation](https://sissopp_developers.gitlab.io/sissopp/quick_start/code_ref.html#sisso-json).
`desc_dim` is fixed to two, so that the model can be shown as a map.

Click **Model Training**. When the training is finished, the report appears:

![The report of a SISSO model](../assets/screenshots/model-report.png)

SISSO Model Report
:   The model, `c0 + c1 * descriptor1 + c2 * descriptor2`, with the expressions of the two
    descriptors in terms of the primary features, the coefficients, the coefficient of
    determination (R2) and the root mean square error (RMSE) on the calculated materials.

Correlation Plot
:   The values predicted by the model against the reference values.

Materials Property Map
:   The predicted target property as a function of the two descriptors, with the calculated
    materials shown as points. The map shows in which regions of the descriptor space the
    materials with the desired property are.

The model can be trained again with other parameters. When you are satisfied, click
**Next** to go to the **Active Learning** page.

## Active Learning

![The Active Learning page](../assets/screenshots/active-learning.png)

Each iteration of the active learning acquires one material from the candidate space:

1. Choose the **Acquisition strategy** – how the next material is selected, see
   [Acquisition strategies](acquisition.md). For the strategies that use it, the
   **exploration parameter** can be changed.
2. Choose the **Calculation method** – how the target property of the selected material
   is obtained:
    * **Copy** takes the value from the candidate space spreadsheet. This is the way to
      test the active learning on a fully calculated dataset;
    * **FHI-aims Workflow** calculates it, see
      [Calculations with FHI-aims](fhi-aims.md).
3. Click **next material**. Up to five iterations can be run in a row by changing the
   number in **run acquisition for … iterations**.

In every iteration the application

* selects a material with the acquisition strategy (for all the strategies except for
  **Random**, an ensemble of SISSO models is trained first to estimate the uncertainty of
  the predictions);
* obtains its target property with the calculation method;
* moves the material from the candidate space to the calculated materials;
* trains a new SISSO model on all the calculated materials.

Below the controls the page shows the material being worked on and, while an FHI-aims
calculation is running, the states of its jobs.

![The results of the active learning](../assets/screenshots/active-learning-results.png)

Statistics and Results
:   The histogram of the target property of the calculated materials, with the materials
    found by the active learning highlighted, and the progress of the active learning
    goal defined by the plugin (e.g. the number of the materials found with the target
    property above a threshold) with the iterations.

Calculated Materials and Candidate Materials
:   The two tables with the current state of the data. The calculated materials have two
    additional columns, the iteration in which the material was acquired (−1 for the
    initial data) and the acquisition strategy used. The tables can be sorted by clicking
    the headers of the columns.

SISSO Model Report
:   The report, the correlation plot and the materials property map of the latest model.

## Downloads

![The Downloads page](../assets/screenshots/downloads.png)

| Button                   | Archive                         | Contents                                                           |
|--------------------------|---------------------------------|--------------------------------------------------------------------|
| **Download aims output** | `fhiaims_output_folder.tar.gz`  | the output files of the FHI-aims calculations, one folder per iteration |
| **Download SISSO models**| `sissomodels.tar.gz`            | the SISSO runs: `test.tar.gz` for the model of the **Model Training** page and `iter_<n>.tar.gz` for the ensemble of every iteration with a model-based acquisition |
| **Download data files**  | `datafiles_folder.tar.gz`       | the calculated and the candidate materials with the features, before the active learning (`…_feature_0.csv`) and in the current state (`…_feature_run.csv`) |

The models in the SISSO runs can be loaded and evaluated with the Python interface of
[SISSO++](https://sissopp_developers.gitlab.io/sissopp/).
