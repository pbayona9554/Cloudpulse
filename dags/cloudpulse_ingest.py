from airflow.decorators import dag, task
from pendulum import datetime
import subprocess
import os

@dag(
    schedule="@daily",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["cloudpulse", "s3", "ingest"],
)
def cloudpulse_ingest():

    @task()
    def generate_and_upload():
        result = subprocess.run(
            ["python", "/opt/airflow/scripts/generate_data.py"],
            capture_output=True,
            text=True,
            env={
                **os.environ,
                "S3_BUCKET": os.environ["S3_BUCKET"],
                "AWS_ACCESS_KEY_ID": os.environ["AWS_ACCESS_KEY_ID"],
                "AWS_SECRET_ACCESS_KEY": os.environ["AWS_SECRET_ACCESS_KEY"],
                "AWS_DEFAULT_REGION": os.environ["AWS_DEFAULT_REGION"],
            }
        )
        print(result.stdout)
        if result.returncode != 0:
            raise Exception(f"Script failed: {result.stderr}")
        return "upload_complete"

    @task()
    def validate_upload(status: str):
        import boto3
        from datetime import date
        s3 = boto3.client("s3")
        bucket = os.environ["S3_BUCKET"]
        prefix = f"raw/orders/{date.today().isoformat()}/"
        response = s3.list_objects_v2(Bucket=bucket, Prefix=prefix)
        count = response.get("KeyCount", 0)
        if count == 0:
            raise Exception("No files found in S3 — upload may have failed!")
        print(f"Validation passed — {count} file(s) found in s3://{bucket}/{prefix}")
        return count

    validate_upload(generate_and_upload())

cloudpulse_ingest()