
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "breath.settings")
django.setup()

from assessments.storage import get_s3_client, get_assessment_bucket

from django.conf import settings

print("Bucket:", settings.AWS_STORAGE_BUCKET_NAME)
print("Region:", settings.AWS_S3_REGION_NAME)

def test_s3_connection():
    s3 = get_s3_client()
    bucket = get_assessment_bucket()

    test_key = "assessments/connection-test.txt"

    # Upload test file
    s3.put_object(
        Bucket=bucket,
        Key=test_key,
        Body=b"Breath Connection S3 connection successful.",
        ContentType="text/plain",
    )

    print("1. Upload successful!")

    # Read test file
    response = s3.get_object(
        Bucket=bucket,
        Key=test_key,
    )

    content = response["Body"].read().decode("utf-8")
    print("2. Read successful:", content)

    # Generate temporary download URL
    url = s3.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": bucket,
            "Key": test_key,
        },
        ExpiresIn=300,
    )

    print("3. Temporary download URL generated!")
    print("S3 connection test completed successfully.")

if __name__ == "__main__":
    test_s3_connection()
