
import boto3
from django.conf import settings
from botocore.config import Config


ALLOWED_VIDEO_TYPES = {
    "video/mp4",
    "video/quicktime",
    "video/webm",
}

MAX_VIDEO_SIZE = 250 * 1024 * 1024  # 250 MB


def get_s3_client():
    return boto3.client(
        "s3",
        region_name=settings.AWS_S3_REGION_NAME,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        config=Config(signature_version=settings.AWS_S3_SIGNATURE_VERSION),
    )


def get_assessment_bucket():
    return settings.AWS_STORAGE_BUCKET_NAME


def generate_assessment_upload(key, content_type):
    s3 = get_s3_client()

    return s3.generate_presigned_post(
        Bucket=get_assessment_bucket(),
        Key=key,
        Fields={
            "Content-Type": content_type,
        },
        Conditions=[
            {"Content-Type": content_type},
            ["content-length-range", 1, MAX_VIDEO_SIZE],
        ],
        ExpiresIn=settings.AWS_S3_UPLOAD_URL_EXPIRY,
    )
