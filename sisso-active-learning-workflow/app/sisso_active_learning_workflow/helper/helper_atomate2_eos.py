#!/usr/bin/env python

import os
from tabulate import tabulate
from sisso_active_learning_workflow.helper.helper_jobflow import (
    get_job_controller,
    get_project,
)


def str_jobflow_status(job_state_info):

    jc = get_job_controller()
    flow_jobnames = job_state_info["job_names"]
    flow_states = [
        jc.get_job_info(job_uuid).state.name for job_uuid in job_state_info["job_uuids"]
    ]
    return tabulate(tuple(zip(flow_jobnames, flow_states)), headers=["Job", "State"])

def copy_jobflow_aims_file(job_state_info, local_folder):
    os.makedirs(local_folder, exist_ok=True)
    jc = get_job_controller()
    flow_jobnames = job_state_info["job_names"]
    flow_uuids = [
        job_uuid for job_uuid in job_state_info["job_uuids"]
    ]
    if flow_uuids:
        worker = get_project().workers[jc.get_job_info(flow_uuids[0]).worker]
        # the host of the worker as configured in jobflow-remote (local or ssh)
        host = worker.get_host()
        host.connect()
        try:
            for jobname, uuid in zip(flow_jobnames, flow_uuids):
                if (jobname == "EOS equilibrium relaxation") or ("Relaxation calculation" in jobname):
                    remote_folder = jc.get_job_info(uuid).run_dir
                    remote_file = os.path.join(remote_folder, "aims.out.gz")
                    local_folder_now = os.path.join(local_folder, jobname)
                    os.makedirs(local_folder_now, exist_ok=True)
                    local_file = os.path.join(local_folder_now, "aims.out.gz")
                    host.get(remote_file, local_file)
        finally:
            host.close()

    return
