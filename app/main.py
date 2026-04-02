from flask import Flask, jsonify
import boto3
import os
from datetime import date

app = Flask(__name__)

@app.route("/health")
def health():
    s3 = boto3.client("s3")
    bucket = os.environ["S3_BUCKET"]
    prefix = f"raw/orders/{date.today().isoformat()}/"
    
    response = s3.list_objects_v2(Bucket=bucket, Prefix=prefix)
    count = response.get("KeyCount", 0)
    
    return jsonify({
        "status": "healthy" if count > 0 else "warning",
        "date": date.today().isoformat(),
        "files_in_s3_today": count,
        "s3_bucket": bucket,
    })

@app.route("/")
def index():
    return jsonify({"service": "CloudPulse", "version": "1.0"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)