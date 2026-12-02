# Part 3: Your own project

A demo project makes all the choices for you. In this part you start a project from files,
as you would with your own data, and make one of the choices yourself: the features.

## Get the files

Open one of your demo projects (**Start** page, **Load Project** with the name of the
project), go to the **Upload** page and click **download example**. The archive contains
the three files a project needs:

| File | Contents |
|------|----------|
| `existing_results.csv` | the 200 known materials: the name, the A and B elements, the bulk modulus and the features |
| `candidate_space.csv` | all the 504 materials, with the same columns; the known ones are removed from the candidates when the file is uploaded |
| `template.geometry.in` | the structure of a cubic perovskite, with `[A]` and `[B]` in place of the species |

Open the spreadsheets to see how they are organized. For your own data you would prepare
files like these, see
[Input files](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/usage/input-files/).

## Create the project

1. In the **Start** page select **Bulk Modulus** as the **Type of Project**, enter
   a **Project Name** (letters, digits, hyphens, underscores and dots) and click
   **New Project**.
2. In the **Upload** page drop the three files into their fields. The page reports what it
   has found in each of them. Click **Next**.

## Choose other features

The atomic stiffnesses used so far are a result of earlier research on these very
materials. What if they were not known?

1. In the **Featurizing** page select only `r_sA`, `r_sB`, `r_valA`, `r_valB`, `ZA` and
   `ZB`, and leave the two stiffnesses out.
2. Train the model and note R2 and the RMSE.
3. Acquire ten materials with the **EI** strategy.

??? note "What we got"

    The model is clearly worse (R2 = 0.55 instead of 0.7), and only two of the ten acquired
    materials were above the threshold: no better than the random selection. The search is
    only as good as the model, and the model is only as good as the features it is
    offered.

Now create one more project and select no user provided features at all, but four of the
**Predefined Atomic Features**: `atomic_r_s`, `atomic_r_val`, `atomic_ea` and `atomic_ip`.
These are properties of the free atoms calculated with FHI-aims, which the application
provides for all the elements; they are added for the A and for the B atom.

??? note "What we got"

    R2 = 0.69, almost as good as with the stiffnesses, and five of the ten acquired
    materials were above the threshold. The electron affinity and the ionization potential
    carry a part of the information that the radii and the atomic numbers lack.

## Where to go from here

* **Your own data for the same property.** Replace the spreadsheets with your materials.
  The candidates do not need a value of the target property if it is going to be
  calculated.
* **Calculating instead of copying.** With FHI-aims and a jobflow-remote project set up,
  the **FHI-aims Workflow** calculation method computes the bulk modulus of each acquired
  material with an equation-of-state workflow, see
  [Calculations with FHI-aims](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/usage/fhi-aims/).
* **Another property.** A target property is defined by a plugin: the example data, the
  goal of the search and the workflow that calculates the property. Plugins for the
  cohesive energy, for double perovskites and for the stability of oxides in acid are
  available in the [SISSO Web App group](https://gitlab.com/FHI-aims-club/sisso-web-app);
  writing your own is described in
  [Creating your plugin](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/plugins/concepts/).
