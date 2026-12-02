# Contributing

Contributions are accepted under the licence of the files they change: the MIT License for
the code, see [LICENSE.txt](LICENSE.txt).

## Licences

The copyright and licence of every file are recorded in [REUSE.toml](REUSE.toml), following
the [REUSE specification](https://reuse.software), and the licence texts are in
[LICENSES/](LICENSES/):

| Part | Licence |
|---|---|
| everything not listed below | MIT, Molecular Simulations from First Principles e.V. (MS1P) and NOMAD-Lab |
| predefined atomic features (`.../helper/data/atomic_features/`) | MIT, Copyright (c) 2021 nomad-lab |
| example data of the plugins (`modules/*/src/**/assets/`) | CC BY 4.0, see "Origin of the data" in each plugin's README (the Pourbaix spreadsheets are MIT) |
| two images of the home page (`.../assets/SISSO_mapping.jpg`, `SISSO_materials_genes.jpg`) | CC BY 4.0, see `ATTRIBUTION.md` next to them |
| `tutorial/` | not yet stated by its authors, see [LICENSES/LicenseRef-SISSO-WebApp-Tutorial.txt](LICENSES/LicenseRef-SISSO-WebApp-Tutorial.txt) |

Each package folder keeps its own `LICENSE.txt` (and `LICENSES/`), because a package's wheel
can only include licence files from inside its folder.

## Rules for changes

1. Never remove or change the copyright lines of MS1P or of third parties.
2. A new file gets an SPDX header, for example in Python:

   ```python
   # SPDX-FileCopyrightText: 2026 NOMAD-Lab
   # SPDX-License-Identifier: MIT
   ```
3. If you add such a header to a file copied from MS1P, keep MS1P as the first holder:
   `SPDX-FileCopyrightText: 2024-2026 Molecular Simulations from First Principles e.V.`,
   then the NOMAD-Lab line.
4. When you first change a package, add `Copyright (c) 2026 NOMAD-Lab` below the MS1P line
   in its `LICENSE.txt`.
5. If you change CC BY data or images, say what changed (in the plugin's README or in
   `ATTRIBUTION.md`); CC BY requires it.
6. Material from elsewhere (code, data, images) needs an entry in `REUSE.toml` with its
   source, holder and licence, and the licence text in `LICENSES/`.
7. Check with `pip install reuse && reuse lint` before committing.

## Tests and documentation

```bash
pip install -e "./sisso-active-learning-workflow/app[tests,docs]"
cd sisso-active-learning-workflow
pytest tests                  # unit and end-to-end tests
mkdocs build --strict         # documentation
```

The development documentation is in
[sisso-active-learning-workflow/docs/development/](sisso-active-learning-workflow/docs/development/).
