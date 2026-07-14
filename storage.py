import boto3
from botocore.client import Config
from botocore.exceptions import ClientError


MINIO_ENDPOINT = "http://localhost:9000"
MINIO_ACCESS_KEY = "admin"
MINIO_SECRET_KEY = "password123"
BUCKET_NAME = "bucket-01"

s3_client = boto3.client(
    "s3",
    endpoint_url = MINIO_ENDPOINT,
    aws_access_key_id = MINIO_ACCESS_KEY,
    aws_secret_access_key = MINIO_SECRET_KEY,
    config = Config(signature_version = "s3v4"),
    region_name = "us-east-1"
)

def ensure_bucket():
    try:
        s3_client.head_bucket(Bucket = BUCKET_NAME)
    except ClientError:
        s3_client.create_bucket(Bucket = BUCKET_NAME)