import csv
import random
import boto3
import os
import time
import logging
from datetime import datetime, timedelta, date
from watchtower import CloudWatchLogHandler

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def setup_cloudwatch_logging():
    handler = CloudWatchLogHandler(
        log_group="/cloudpulse/pipeline",
        stream_name=f"ingest-{date.today().isoformat()}",
    )
    logger.addHandler(handler)
    return handler

def put_metric(name, value, unit="Count"):
    cloudwatch = boto3.client("cloudwatch")
    cloudwatch.put_metric_data(
        Namespace="CloudPulse",
        MetricData=[{
            "MetricName": name,
            "Value": value,
            "Unit": unit,
        }]
    )

def generate_orders(num_rows=100):
    products = ["Widget A", "Widget B", "Gadget X", "Gadget Y", "Doohickey Z"]
    customers = [f"customer_{i}" for i in range(1, 21)]
    rows = []
    for i in range(num_rows):
        rows.append({
            "order_id": i + 1,
            "customer": random.choice(customers),
            "product": random.choice(products),
            "amount": round(random.uniform(10.0, 500.0), 2),
            "order_date": (datetime.today() - timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d")
        })
    return rows

def save_csv(rows, filename="orders.csv"):
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return filename

def upload_to_s3(filename):
    bucket = os.environ["S3_BUCKET"]
    key = f"raw/orders/{date.today().isoformat()}/{filename}"
    s3 = boto3.client("s3")
    s3.upload_file(filename, bucket, key)
    logger.info(f"Uploaded to s3://{bucket}/{key}")
    return key

if __name__ == "__main__":
    handler = setup_cloudwatch_logging()
    start = time.time()

    try:
        logger.info("Starting CloudPulse ingest pipeline")
        rows = generate_orders()
        filename = save_csv(rows)
        upload_to_s3(filename)

        duration = round(time.time() - start, 2)
        put_metric("RowsIngested", len(rows))
        put_metric("PipelineDurationSeconds", duration, unit="Seconds")
        put_metric("PipelineSuccess", 1)

        logger.info(f"Pipeline complete — {len(rows)} rows in {duration}s")

    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        put_metric("PipelineSuccess", 0)
        raise

    finally:
        handler.flush()