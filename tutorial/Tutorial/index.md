# SISSO Web App tutorial

The [SISSO active learning workflow](https://gitlab.com/FHI-aims-club/sisso-web-app/sisso-active-learning-workflow)
is a web application for artificial-intelligence-guided materials exploration. It trains
interpretable models of a materials property with the
[SISSO](https://gitlab.com/sissopp_developers/sissopp) method, and uses them to decide which
material to calculate next with [FHI-aims](https://fhi-aims.org).

In this tutorial you search for cubic ABO~3~ perovskites with a large bulk modulus:

| Part | What you do | Time |
|------|-------------|------|
| [Setup](setup.md) | install the application and the plugin with the data | 15 min |
| [Part 1: A SISSO model](part-1.md) | train a model of the bulk modulus and read its report | 10 min |
| [Part 2: Active learning](part-2.md) | let the model select the materials, and compare it with a random selection | 15 min |
| [Part 3: Your own project](part-3.md) | start a project from files, and see how the choice of the features changes the search | 15 min |

No FHI-aims calculations are run in the tutorial: the bulk moduli of all the materials are
already calculated, so the search can be tried out in seconds instead of hours.

## The task

The dataset contains 504 cubic ABO~3~ perovskites with their bulk moduli, calculated with
FHI-aims (L. Foppa *et al.*, [Phys. Rev. Lett. **129**, 055301 (2022)](https://doi.org/10.1103/PhysRevLett.129.055301)).
We pretend to know only 200 of them, all with a bulk modulus *below* 1.3 eV/Å^3^. Among the
other 304, the *candidates*, 81 have a bulk modulus above 1.35 eV/Å^3^. The task is to find
as many of these as possible with as few calculations as possible, although the model has
never seen a material like them.

## What is not covered

This tutorial is deliberately short. Everything else is in the
[documentation of the application](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/):

* the installation in detail, the configuration and the deployment;
* the [walkthrough](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/usage/walkthrough/)
  of all the pages and options;
* the [calculations with FHI-aims](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/usage/fhi-aims/);
* [creating a plugin](https://fhi-aims-club.gitlab.io/sisso-web-app/sisso-active-learning-workflow/plugins/concepts/)
  for your own target property.

The fundamentals of the SISSO method are described in R. Ouyang *et al.*,
[Phys. Rev. Materials **2**, 083802 (2018)](https://doi.org/10.1103/PhysRevMaterials.2.083802).
