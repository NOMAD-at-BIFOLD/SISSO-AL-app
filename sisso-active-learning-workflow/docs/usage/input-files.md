# Input files

A project needs two spreadsheets and the description of the structures of the materials.
The example files of a plugin, which can be downloaded in the **Upload** page of a demo
project, show the formats.

## Spreadsheets

Both spreadsheets are CSV files with a header line.

### Existing results

One line per calculated material.

| Column                 | Required | Contents                                                                 |
|------------------------|----------|--------------------------------------------------------------------------|
| `material`             | yes      | unique name of the material                                              |
| template atoms         | with a structural template | one column per template atom, named as the atom in the template, containing the chemical symbol of the element |
| `formula`              | with a structural database | chemical formula of the material, as stored in the database |
| the target property    | yes      | named exactly as the target property of the type of the project, with the unit in parentheses, e.g. `cohesive_energy (eV/atom)` |
| any other columns      | no       | numbers; they are offered as the *user provided features*                |

```text
material,A,B,cohesive_energy (eV/atom),r_sA,r_sB
SrCdO3,Sr,Cd,4.9723,1.96785,1.24345
PmSbO3,Pm,Sb,6.6481,1.98305,1.01025
```

### Candidate space

One line per candidate material, with the same columns as the existing results.

The column of the target property is needed for the **Copy** calculation method: its
values are not used for the selection of the materials, only copied when a material is
acquired. This is the way to test the active learning on a dataset for which the target
property of all the materials is already known.

Materials which are also in the existing results are removed from the candidate space
when the files are uploaded.

!!! note "Features"

    The features used in the models must have a value for every material of both
    spreadsheets, and must be given in the same units in both.

## Structures

The structures of the materials are needed to calculate the target property of the
acquired materials. Which of the two ways is used is defined by the plugin.

### Structural template

If all the materials have the same structure and differ only by the elements, the structure
is given once, as an FHI-aims `geometry.in` file in which some of the species are replaced
by *template atoms* – names in square brackets. The name of the file has to end with
`geometry.in`.

```text
lattice_vector 3.71865 0.00000 0.00000
lattice_vector 0.00000 3.71865 0.00000
lattice_vector 0.00000 0.00000 3.71865
atom_frac 0.5 0.5 0.5 [A]
atom_frac 0.0 0.0 0.0 [B]
atom_frac 0.5 0.0 0.0 O
atom_frac 0.0 0.5 0.0 O
atom_frac 0.0 0.0 0.5 O
```

For every template atom there has to be a column of the same name (here `A` and `B`) in
the spreadsheets. The structure of a material is obtained by replacing the template atoms
with the elements from these columns. The template atoms are also the atoms for which the
[predefined atomic features](atomic-features.md) are added.

### Structural database

If the materials have different structures, they are given in an
[ASE database](https://wiki.fysik.dtu.dk/ase/ase/db/db.html) file with the `.db`
extension. The spreadsheets then need a `formula` column, by which the structures are
found in the database. The predefined atomic features are averaged over the atoms of
the structure.
