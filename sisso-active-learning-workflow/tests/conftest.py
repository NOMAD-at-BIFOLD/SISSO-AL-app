# tests/conftest.py
import os
import sys
from pathlib import Path

import pytest

# ----------------------------------------------------------------
# Make the plugin of the end-to-end tests available to the app.
# The plugins are discovered when the app is imported for the first
# time, so this has to be done before any test module is imported.
# ----------------------------------------------------------------
sys.path.insert(0, str(Path(__file__).parent / "e2e" / "plugins"))


# ----------------------------------------------------------------
# Workaround: in a shell with the Intel oneAPI environment loaded
# (FI_PROVIDER_PATH pointing to the libfabric providers of Intel MPI)
# the interpreter aborts at exit after sissopp was imported ("double
# free or corruption", exit code 134) even if all the tests have
# passed. If sissopp was imported, leave with the exit status of
# pytest before the interpreter shuts down.
# ----------------------------------------------------------------
_exit_status = 0


def pytest_sessionfinish(session, exitstatus):
    global _exit_status
    _exit_status = int(exitstatus)


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config):
    if "sissopp" in sys.modules:
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(_exit_status)
