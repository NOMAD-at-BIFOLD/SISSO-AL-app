# Part 2: Active learning

In every iteration of the active learning one candidate is selected, its bulk modulus is
obtained, the material is added to the known ones and the model is trained again. The
question of this part is: does it matter *how* the candidate is selected?

The **Calculation method** stays at **Copy** in the whole tutorial: the bulk modulus of the
selected material is taken from the dataset. With **FHI-aims Workflow** it would be
calculated, which takes hours per material instead of seconds.

## The baseline: a random selection

1. Select the **Random** acquisition strategy.
2. Set **run acquisition for … iterations** to 5 and click **next material**. Wait until
   the button shows **next material** again, and click it once more, so that ten materials
   are acquired.

The **Active Learning Success Rate** plot counts the acquired materials with a bulk modulus
above 1.35 eV/Å^3^. In the histogram the acquired materials are shown in red.

![Ten materials selected randomly](assets/ten-random.png)

As 81 of the 304 candidates are above the threshold, a random selection finds two or three
of them in ten attempts on average. Your numbers will differ: it is random.

## The model selects

Start again from the same point: go to the **Start** page, load the demo project once more
(this creates a new project), and repeat [Part 1](part-1.md) with the defaults up to the
**Active Learning** page. Then

1. select the **EI** (expected improvement) acquisition strategy;
2. acquire ten materials as before. An iteration takes longer now, because an ensemble of
   ten SISSO models is trained to estimate how uncertain the predictions are.

![Ten materials selected with the expected improvement](assets/ten-ei.png)

In our runs six to nine of the ten materials selected by the model were above the
threshold, two to three times more than with the random selection. All of them are at the
upper edge of the histogram: the model has found the region of the stiff perovskites,
although none of the 200 materials it was trained on is above 1.3 eV/Å^3^.

!!! question "Look at the results"

    * Sort the **Calculated Materials** table by the `active_learning_iteration` column to
      see the acquired materials. Which elements are in the A and B positions? Is this
      what you expect from the descriptors of Part 1?
    * Compare the **SISSO Model Report** at the bottom of the page with the one of Part 1.
      The model is trained again after every iteration; did the descriptors change?

## More to try

* **PI** (probability of improvement) and **UCB** (upper confidence bound) are the other
  two strategies. UCB has an **exploration parameter**: the larger it is, the more the
  materials with uncertain predictions are preferred. Try 0.5 and 5.
* Continue one of the projects for ten more iterations. Does the success rate stay the
  same when the best candidates are used up?

The strategies and their formulas are described in
[Acquisition strategies](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/usage/acquisition/).

The data of a project, including the tables with the acquired materials and all the SISSO
models, can be downloaded in the **Downloads** page.
