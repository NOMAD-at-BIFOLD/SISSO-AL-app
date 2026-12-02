# ----------------------------------------
# MongoDB Helper Functions for SISSO Active Learning Workflow
# ----------------------------------------

import pymongo
import pandas as pd
from bson.binary import Binary
from datetime import datetime
import tarfile
import os
import gridfs
from sisso_active_learning_workflow.helper import SETTINGS
from sisso_active_learning_workflow.helper.helper_sessions import validate_session_id
from sisso_active_learning_workflow.helper.helper_jobflow import (
    get_job_controller,
    get_jobstore,
)

client = pymongo.MongoClient(SETTINGS.MONGODB_URI)

db = client[SETTINGS.MONGODB_DATABASE]


def get_running_data_collection():
    return db["running-data"]


def save_df_in_db(df, name, session_id):
    """Store a DataFrame in MongoDB under a given name and session ID."""
    validate_session_id(session_id)
    col_running_data = get_running_data_collection()
    col_running_data.update_one(
        {"name": name, "session_id": session_id},
        {"$set": {"content": df.to_dict("records")}},
        upsert=True,
    )
    return


def load_df_from_db(name, session_id):
    """Retrieve a DataFrame from MongoDB by name and session ID."""
    validate_session_id(session_id)
    col_running_data = get_running_data_collection()
    if col_running_data.find_one({"name": name, "session_id": session_id}) == None:
        return None
    dict_records = col_running_data.find_one({"name": name, "session_id": session_id})[
        "content"
    ]
    df = pd.DataFrame(dict_records)
    return df


def save_content_in_db(content, name, session_id, tags=[]):
    """Save arbitrary JSON-serializable content to MongoDB."""
    validate_session_id(session_id)
    col_running_data = get_running_data_collection()
    query = {"name": name, "session_id": session_id}
    query.update(tags)
    col_running_data.update_one(
        query,
        {"$set": {"content": content}},
        upsert=True,
    )
    return


def load_content_from_db(name, session_id, tags=[]):
    """Load arbitrary content from MongoDB."""
    validate_session_id(session_id)
    col_running_data = get_running_data_collection()
    query = {"name": name, "session_id": session_id}
    query.update(tags)
    if col_running_data.find_one(query) == None:
        return None
    content = col_running_data.find_one(query)[
        "content"
    ]
    return content

def save_large_content_in_db(content, name, session_id):
    """Save large content (e.g., binary files) to MongoDB GridFS."""
    validate_session_id(session_id)
    fs = gridfs.GridFS(db)
    for f in fs.find({"filename":name, "session_id":session_id}):
        fs.delete(f._id)
    fs.put(content, filename=name, session_id = session_id, encoding='utf-8')
    return

def load_large_content_from_db(name, session_id, tags=[]):
    """Load large content from MongoDB GridFS."""
    validate_session_id(session_id)
    fs = gridfs.GridFS(db)
    query = {"filename": name, "session_id": session_id}
    if fs.find_one(query) == None:
        return None
    content = fs.find_one(query).read()
    return content


def save_gz_as_bson(file_path, iteration, jobtype, session_id):
    """Save a .gz file as binary data (BSON) in MongoDB."""
    validate_session_id(session_id)
    # Connect to MongoDB
    col_running_data = get_running_data_collection()

    try:
        # Read the file from the filesystem
        with open(file_path, 'rb') as f:
            file_data = f.read()

        # Determine MIME type
        mime_type = 'application/octet-stream'

        # Prepare the document
        document = {
            'filename': os.path.basename(file_path),
            'session_id': session_id,
            'iteration': iteration,
            'jobtype': jobtype,
            'data': Binary(file_data),
            'contentType': mime_type,
            'uploadDate': datetime.utcnow(),
        }

        # Insert the document into MongoDB
        result = col_running_data.insert_one(document)
        print(f'File saved with _id: {result.inserted_id}')
    except Exception as e:
        print('Error saving file:', e)


def create_targz(folder_path, output_filename):
    """Compress a folder into a .tar.gz archive."""
    with tarfile.open(output_filename, "w:gz") as tar:
        tar.add(folder_path, arcname=os.path.basename(folder_path))

def write_aimsoutgz_in_tempfile(aims_outputdir, session_id):
    """Extract all stored aims.out.gz files and write them to disk."""
    validate_session_id(session_id)
    col_running_data = get_running_data_collection()
    for file_now in col_running_data.find({'filename':"aims.out.gz", "session_id":session_id}):
        iteration = file_now['iteration']
        jobtype = file_now['jobtype']
        destination_path = os.path.join(aims_outputdir, str(iteration))
        destination_path = os.path.join(destination_path, jobtype)
        os.makedirs(destination_path, exist_ok=True)
        destination_path = os.path.join(destination_path, "aims.out.gz")
        with open(destination_path, 'wb') as f:
            f.write(file_now['data'])
    output_targz_file = os.path.join(os.path.split(aims_outputdir)[0], "fhiaims_output_folder.tar.gz")
    create_targz(aims_outputdir, output_targz_file)
    return

def write_sissomodels_in_tempfile(sissomodels_outputdir, session_id):
    """Write SISSO model output files to disk and compress them."""
    validate_session_id(session_id)
    col_running_data = get_running_data_collection()
    for file_now in col_running_data.find({'jobtype':"sisso_fit", "session_id":session_id}):
        filename = file_now["filename"]
        destination_path = os.path.join(sissomodels_outputdir, filename)
        os.makedirs(sissomodels_outputdir, exist_ok=True)
        with open(destination_path, 'wb') as f:
            f.write(file_now['data'])
    output_targz_file = os.path.join(os.path.split(sissomodels_outputdir)[0], "sissomodels.tar.gz")
    create_targz(sissomodels_outputdir, output_targz_file)
    return


def write_datafilesgz_in_tempfile(datafiles_outputdir, session_id):
    """Export key CSV dataframes from MongoDB to disk and compress them."""
    validate_session_id(session_id)
    filenames = ["candidate_materials_feature_0.csv", "candidate_materials_feature_run.csv",
                 "calculated_materials_feature_0.csv", "calculated_materials_feature_run.csv"]
    for fn in filenames:
        df = load_df_from_db(fn, session_id)
        destination_path = os.path.join(datafiles_outputdir, fn)
        df.to_csv(destination_path, index=False)
    output_targz_file = os.path.join(os.path.split(datafiles_outputdir)[0], "datafiles_folder.tar.gz")
    create_targz(datafiles_outputdir, output_targz_file)
    return

def save_j_id(j_id):
    """Track JobFlow flow IDs across sessions for post-analysis."""
    # save flow db ids into the database
    all_flows = load_content_from_db("all_flows", "flows_across_all_sessions")
    if all_flows is None:
        all_flows = {"j_ids":[j_id[0]], "n_flows":1}
    else:
        all_flows["j_ids"].append(j_id[0])
        all_flows["n_flows"] += 1
    save_content_in_db(all_flows, "all_flows", "flows_across_all_sessions")

def get_total_compute_time_hours():
    """
    Estimate total compute time (in hours) from all tracked JobFlow jobs.
    Adds 10 minutes overhead per flow.
    """
    jc = get_job_controller()
    js = get_jobstore()
    js.connect()
    all_flows = load_content_from_db("all_flows", "flows_across_all_sessions")
    if all_flows is None:
        all_flows = {"j_ids":[], "n_flows":0}
    db_ids = all_flows["j_ids"]
    n_flows = all_flows["n_flows"]
    total_hours = n_flows * (10.0 / 60) # 10 minutes to start/end the job in dynamic nodes
    for db_id in db_ids:
        for job_uuid in jc.get_flows_info(db_ids=db_id)[0].job_ids:
            job_info = jc.get_job_info(job_uuid)
            if job_info.start_time is None or job_info.end_time is None:
                continue
            total_hours += (job_info.end_time - job_info.start_time).total_seconds() / 3600
    return total_hours