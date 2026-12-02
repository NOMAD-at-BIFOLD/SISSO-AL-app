# Part 1: A SISSO model

In this part you train a SISSO model of the bulk modulus on the 200 known perovskites.

## Load the demo project

1. In the **Start** page select *Actively Search Perovskites with Large Bulk Modulus* and
   click **Load Demo Project**.
2. The **Upload** page opens with the data already uploaded. It reports 200 materials in
   the spreadsheet of the calculated materials and 504 in the one of the candidates: the
   known materials are listed there as well, and are removed from the candidates
   automatically, which leaves 304. Note the name of the project shown below the
   navigation: with it you can come back to the project later.
3. Click **Next**.

## Select the features

SISSO builds the model from *primary features*: properties that are known for every
material, the calculated ones and the candidates, without any calculation of the material
itself. Here these are properties of the A and B atoms.

![The Featurizing page of the demo project](assets/featurizing.png)

The demo has eight features preselected in the **User Provided Features** table: the radii
of the s and of the valence orbitals (`r_s`, `r_val`), the atomic numbers (`Z`) and the
*atomic stiffnesses* of the A and B atoms. Keep them and click
**Select Features and Continue**.

## Train the model

In the **Model Training** page click **Model Training**. After about ten seconds the report
appears:

![The report of the model](assets/model-report.png)

SISSO combines the primary features with mathematical operators into millions of
expressions, and selects the two of them, the *descriptors*, whose linear combination
describes the data best:

```text
bulk modulus = 1 - 0.12 * descriptor1 + 0.09 * descriptor2

descriptor1 = r_valA / A_atomic_stiffness + cbrt(ZB)
descriptor2 = (B_atomic_stiffness + A_atomic_stiffness) / cbrt(ZB)
```

Unlike a neural network, the model can be read: the bulk modulus grows with the stiffnesses
of the two atoms, and decreases for a large A atom and for a heavy B atom.

!!! question "Look at the report"

    * How good is the model? R2 is 0.7 and the RMSE is 0.12 eV/Å^3^, while the bulk moduli
      of the known materials span 0.4 to 1.3 eV/Å^3^. The model is rough, but it captures
      the trend, which is all the search needs.
    * In the **Materials Property Map**, where are the materials with the largest predicted
      bulk modulus? In the top left corner: a small `descriptor1` and a large `descriptor2`.
      The map is darker there than at any of the known materials (the points). This is
      where the search will go in Part 2.

The parameters of SISSO (**Show SISSO parameters**) are described in the
[walkthrough](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/usage/walkthrough/#model-training).
The defaults are fine for this tutorial.

Click **Next** to go to the **Active Learning** page, and continue with
[Part 2](part-2.md).
