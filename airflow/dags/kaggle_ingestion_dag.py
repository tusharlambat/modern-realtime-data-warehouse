    download_task >> extract_task
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
import os
import shutil
import subprocess
import logging

# =====================================================
# CONFIG
# =====================================================

DATASET = "olistbr/brazilian-ecommerce"
FILE_NAME = "olist_customers_dataset.csv"

RAW_PATH = "/opt/airflow/data/raw"
DOWNLOAD_PATH = f"{RAW_PATH}/downloads"
EXTRACT_PATH = f"{RAW_PATH}/customers"
ARCHIVE_PATH = f"{RAW_PATH}/archive"

# =====================================================
# FUNCTIONS
# =====================================================

def create_folders():
    """
    Create required folders
    """
    os.makedirs(DOWNLOAD_PATH, exist_ok=True)
    os.makedirs(EXTRACT_PATH, exist_ok=True)
    os.makedirs(ARCHIVE_PATH, exist_ok=True)

    logging.info("✅ Folder structure ready")


def download_kaggle_data():
    """
    Download dataset from Kaggle
    """
    cmd = [
        "kaggle",
        "datasets",
        "download",
        "-d",
        DATASET,
        "-p",
        DOWNLOAD_PATH,
        "--unzip"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        raise Exception(f"❌ Kaggle Download Failed: {result.stderr}")

    logging.info("✅ Dataset downloaded successfully")


def extract_required_file():
    """
    Move required CSV to target folder
    """
    source_file = os.path.join(DOWNLOAD_PATH, FILE_NAME)
    target_file = os.path.join(EXTRACT_PATH, FILE_NAME)

    if not os.path.exists(source_file):
        raise FileNotFoundError(f"❌ File not found: {FILE_NAME}")

    shutil.move(source_file, target_file)

    logging.info("✅ Required file moved successfully")


def archive_remaining_files():
    """
    Move remaining files to archive
    """
    for file in os.listdir(DOWNLOAD_PATH):
        source = os.path.join(DOWNLOAD_PATH, file)
        target = os.path.join(ARCHIVE_PATH, file)

        if os.path.isfile(source):
            shutil.move(source, target)

    logging.info("✅ Remaining files archived")


# =====================================================
# DEFAULT ARGS
# =====================================================

default_args = {
    "owner": "tushar",
    "depends_on_past": False,
    "start_date": datetime(2024, 1, 1),
    "retries": 2,
    "retry_delay": timedelta(minutes=2)
}

# =====================================================
# DAG
# =====================================================

with DAG(
    dag_id="kaggle_ingestion_dag",
    default_args=default_args,
    schedule_interval=None,
    catchup=False,
    tags=["kaggle", "ingestion", "bronze"]
) as dag:

    task_create_folders = PythonOperator(
        task_id="create_folders",
        python_callable=create_folders
    )

    task_download = PythonOperator(
        task_id="download_kaggle_data",
        python_callable=download_kaggle_data
    )

    task_extract = PythonOperator(
        task_id="extract_customers_file",
        python_callable=extract_required_file
    )

    task_archive = PythonOperator(
        task_id="archive_remaining_files",
        python_callable=archive_remaining_files
    )

    # Task Flow
    task_create_folders >> task_download >> task_extract >> task_archive