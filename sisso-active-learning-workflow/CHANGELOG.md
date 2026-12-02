# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-10-12

The first public release, under the MIT License.

### The application

- The workflow in six pages: Start, Upload, Featurizing, Model Training, Active Learning and
  Downloads, with demo projects, new projects and resuming of the existing projects.
- SISSO models trained with SISSO++, with a report, a correlation plot and a materials
  property map.
- Active learning with the Random, PI, EI and UCB acquisition strategies; the uncertainties
  are estimated with a bootstrap ensemble of SISSO models.
- The target property of the acquired materials is copied from precalculated data, or
  calculated with FHI-aims workflows (atomate2, jobflow-remote).
- Target properties are provided by plugins, which are discovered as subpackages of the
  `sisso_active_learning_workflow_modules` namespace package.

### Changed since the internal version 0.0.1

- The `sisso-app` command starts the application; it has the `--host` and `--port` options.
- Settings in `~/.sisso-active-learning-workflow.yaml` or in the `SISSO_AL_` environment
  variables: the MongoDB server and database, the jobflow-remote project, the debug mode.
  The debug mode is switched off by default.
- The predefined atomic features are included in the package; the dependency on the
  `atomic-features-package` is removed.
- `sissopp` is imported at run time: without it the application starts and shows a message.
- The project names are validated wherever they are used in the paths and in the
  database queries. They can contain only letters, digits, underscores, hyphens and dots.
- If the model training or an iteration of the active learning fails, the project is set
  back, the error is shown in the page, and the step can be repeated.
- The candidates with too uncertain predictions are excluded relative to the spread of
  the target property (five standard deviations) instead of the absolute value of 1;
  a plugin can set the limit with the new optional `max_uncertainty` field.
- The FHI-aims output files are fetched with the connection of the jobflow-remote worker,
  for local and remote workers.
- The modules of the pages have descriptive names (`home.py`, `start.py`, …), and the module
  of a plugin is `information.py`; plugins with `informations.py` are still loaded.
- The in-app help texts describe the formats of the files as they are read.

### Fixed

- The images and the style sheet were not served if the application was started from
  another directory.
- Featurizing with a structural database failed when the database was loaded back from
  the project.
- The MLI acquisition function returned NaN for the predictions with zero uncertainty.
- The **Random** acquisition strategy selected the same position of the candidate table
  in consecutive iterations, and the bootstrap samples of the ensemble were the same in
  every iteration: the background processes inherited the state of the random generator.
- The navigation failed for an empty session.
- `SISSOSubPackage.update_active_learning_goal` had a different signature than the one
  used by the application.

### Added for development

- Documentation built with MkDocs in `docs/`.
- Unit tests, end-to-end tests of the whole workflow with a test plugin, and tests of the
  contract between the application and the plugins.
- GitLab CI: unit tests, end-to-end tests, packaging and documentation.
