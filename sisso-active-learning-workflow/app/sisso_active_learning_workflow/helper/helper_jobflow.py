# ------------------------------------------------------------
# Access to the jobflow-remote project used by the app
# ------------------------------------------------------------
#
# The project is set with the JOBFLOW_PROJECT setting. If it is not set,
# the default jobflow-remote project is used.

from functools import lru_cache

import jobflow_remote
from jobflow_remote.config import ConfigManager
from jobflow_remote.jobs.jobcontroller import JobController

from sisso_active_learning_workflow.helper import SETTINGS


def get_project():
    """Get the configuration of the jobflow-remote project used by the app."""
    return ConfigManager().get_project(SETTINGS.JOBFLOW_PROJECT)


@lru_cache(maxsize=1)
def get_job_controller():
    """Get the JobController of the jobflow-remote project used by the app."""
    return JobController.from_project(get_project())


def get_jobstore():
    """Get the JobStore of the jobflow-remote project used by the app."""
    return jobflow_remote.get_jobstore(project_name=SETTINGS.JOBFLOW_PROJECT)
