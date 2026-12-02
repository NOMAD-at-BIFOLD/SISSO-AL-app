"""
Check an installed (not editable) sisso-active-learning-workflow package.

Run it with the Python of the environment the package is installed in, from
a directory other than the repository, so that the installed package is used:

    python /path/to/ci/check_package.py
"""

import importlib.metadata
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

DISTRIBUTION = "sisso-active-learning-workflow"
PACKAGE = "sisso_active_learning_workflow"
DATA_FILES = [
    "assets/ATTRIBUTION.md",
    "assets/SISSO_active_learning.jpg",
    "assets/SISSO_mapping.jpg",
    "assets/SISSO_materials_genes.jpg",
    "assets/SISSO_reduce_calculations.jpg",
    "assets/style.css",
    "helper/data/atomic_features/LICENSE.txt",
    "helper/data/atomic_features/README.md",
    "helper/data/atomic_features/no_spin_pbesol_really_tight.csv",
]
PAGES = ["/", "/start", "/upload", "/featurizing", "/model_training", "/active_learning", "/downloads"]


def main():
    warnings.simplefilter("ignore")
    import sisso_active_learning_workflow

    package_dir = Path(sisso_active_learning_workflow.__file__).parent
    assert "site-packages" in package_dir.parts, f"not an installed package: {package_dir}"

    # the files of the distribution
    files = [str(f) for f in importlib.metadata.files(DISTRIBUTION)]
    for data_file in DATA_FILES:
        assert f"{PACKAGE}/{data_file}" in files, f"{data_file} is not packaged"
        assert (package_dir / data_file).is_file(), f"{data_file} is not installed"
    assert any(f.endswith("licenses/LICENSE.txt") for f in files), "the license is not packaged"
    unexpected = [
        f
        for f in files
        if not f.startswith((PACKAGE + "/", PACKAGE.replace("_", "-"), PACKAGE + "-"))
        and not f.startswith("../")
    ]
    assert not unexpected, f"unexpected files in the package: {unexpected}"
    for forbidden in ["/cache/", ".db", "/tests/", "/backups/"]:
        found = [f for f in files if forbidden in f or f.endswith(forbidden)]
        assert not found, f"files that must not be packaged: {found}"

    # the metadata
    metadata = importlib.metadata.metadata(DISTRIBUTION)
    assert metadata["License-Expression"] == "MIT", metadata["License-Expression"]
    assert metadata.get_payload().strip(), "the README is not in the metadata"

    # the app can be built, serves its pages and assets
    import dash
    from sisso_active_learning_workflow.app import server

    assert [p["path"] for p in dash.page_registry.values()] == PAGES
    client = server.test_client()
    assert client.get("/dash/").status_code == 200
    assert client.get("/dash/assets/SISSO_mapping.jpg").status_code == 200
    assert client.get("/dash/assets/style.css").status_code == 200

    # the console entry point
    command = shutil.which("sisso-app", path=str(Path(sys.executable).parent))
    assert command, "the sisso-app command is not installed"
    result = subprocess.run([command, "--help"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "--port" in result.stdout and "--host" in result.stdout

    print(f"{DISTRIBUTION} {importlib.metadata.version(DISTRIBUTION)}: the package is OK")


if __name__ == "__main__":
    main()
