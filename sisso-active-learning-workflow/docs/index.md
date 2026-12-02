# SISSO Active Learning Workflow

A web application for artificial-intelligence-guided materials exploration. It combines
symbolic regression with [SISSO](https://gitlab.com/sissopp_developers/sissopp) and
first-principles calculations with [FHI-aims](https://fhi-aims.org) in an active learning
loop, and guides the user through the whole process in the browser.

![The home page of the application](assets/screenshots/home.png)

## The active learning loop

The application starts from a set of materials with a known target property (the
*calculated materials*) and a set of materials to explore (the *candidate materials*):

1. a SISSO model of the target property is trained on the calculated materials;
2. the model and its uncertainty are used to pick the most promising candidate
   (the *acquisition*);
3. the target property of this candidate is obtained, either from precalculated data or
   with an FHI-aims calculation;
4. the candidate is moved to the calculated materials, and the loop starts again.

```mermaid
flowchart LR
    C[Calculated materials] --> M[SISSO model]
    M --> A[Acquisition]
    S[Candidate materials] --> A
    A --> P[Target property<br>copy or FHI-aims]
    P --> C
```

## The pages of the application

| Page                | What is done there                                                              |
|---------------------|---------------------------------------------------------------------------------|
| **Start**           | load a demo project, create a new project or resume an existing one            |
| **Upload**          | upload the calculated materials, the candidate materials and the structures    |
| **Featurizing**     | select the primary features for SISSO                                           |
| **Model Training**  | train a SISSO model, inspect the descriptors and the materials property map    |
| **Active Learning** | acquire new materials and obtain their target property                          |
| **Downloads**       | download the FHI-aims outputs, the SISSO models and the data files             |

They are described in detail in the [walkthrough](usage/walkthrough.md). The standalone 
[Tutorial](https://fhi-aims-club.gitlab.io/tutorials/sisso-webapp-tutorial/) is also available.

## Architecture

The application is built with [Plotly Dash](https://dash.plotly.com), so that the data
science code (pandas, SISSO++) is called directly from the callbacks of the pages.

```mermaid
flowchart TB
    B[Browser] <--> W[Web application<br>Dash / Flask]
    W <--> D[(MongoDB<br>projects and results)]
    W --> S[SISSO++<br>model training]
    W <--> G[Plugins<br>target properties]
    G --> J[atomate2 + jobflow-remote<br>workflows and job management]
    J --> F[FHI-aims<br>on a local machine, a cluster or a cloud]
```

* **MongoDB** stores the data of the projects, the states of the workflows and the results.
* **SISSO++** is called through its Python interface to train the models.
* **Plugins** define the target properties: the demo data, the texts shown in the
  application and the workflow that calculates the property of a new material. New use
  cases are added by [writing a plugin](plugins/concepts.md), without changing the
  application.
* **atomate2** provides the FHI-aims workflows, and **jobflow-remote** runs them on a local
  machine, an institutional cluster, an HPC center or a cloud.

## Where to go next

* [Install the application](installation/prerequisites.md) and
  [run it](usage/running.md).
* Follow the [walkthrough](usage/walkthrough.md) or a 
  [Tutorial](https://fhi-aims-club.gitlab.io/tutorials/sisso-webapp-tutorial/) with a demo project.
* [Create a plugin](plugins/concepts.md) for your own target property.

## Citing

If you use this application, please cite it with the metadata in the `CITATION.cff` file of
the repository, together with the SISSO method and its SISSO++ implementation:

* R. Ouyang, S. Curtarolo, E. Ahmetcik, M. Scheffler, and L. M. Ghiringhelli,
  *SISSO: A compressed-sensing method for identifying the best low-dimensional descriptor
  in an immensity of offered candidates*, Phys. Rev. Materials **2**, 083802 (2018).
* T. A. R. Purcell, M. Scheffler, C. Carbogno, and L. M. Ghiringhelli,
  *SISSO++: A C++ Implementation of the Sure-Independence Screening and Sparsifying
  Operator Approach*, J. Open Source Softw. **7**, 3960 (2022).
* T. A. R. Purcell, M. Scheffler, and L. M. Ghiringhelli,
  *Recent advances in the SISSO method and their implementation in the SISSO++ code*,
  J. Chem. Phys. **159** (11) (2023).

## License

The application is distributed under the MIT License. The predefined atomic features are
taken from the NOMAD
[atomic-features-package](https://gitlab.mpcdf.mpg.de/nomad-lab/ai-toolkit/packages/atomic-features-package),
which is distributed under the MIT License as well.

Two of the images of the home page of the application are adapted from the scheme of the
workflow in A. S. Nair, L. Foppa, and M. Scheffler, *Materials-Discovery Workflows Guided by
Symbolic Regression: Identifying Acid-Stable Oxides for Electrocatalysis*,
[arXiv:2412.05947](https://arxiv.org/abs/2412.05947) (2024), and are distributed under the
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license. The details are in
the `assets/ATTRIBUTION.md` file of the package.
