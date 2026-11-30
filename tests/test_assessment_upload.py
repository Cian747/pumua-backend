
import requests
import getpass
import os

DJANGO_URL = "http://127.0.0.1:8000"
TOKEN = getpass.getpass("Paste your Django access token: ")

video_path = input("Enter the full path to your MP4 video: ").strip()

if not os.path.isfile(video_path):
    raise FileNotFoundError("Video file was not found.")

file_size = os.path.getsize(video_path)

# 1. Ask Django to generate a fresh S3 upload request
upload_response = requests.post(
    f"{DJANGO_URL}/api/v1/assessments/uploads/",
    headers={
        "Authorization": f"Bearer {TOKEN}",
    },
    json={
        "content_type": "video/mp4",
        "file_size": file_size,
    },
    timeout=30,
)


print("Django upload request:", upload_response.status_code)
upload_response.raise_for_status()

upload_data = upload_response.json()

upload_url = upload_data["upload_url"]
fields = upload_data["fields"]
assessment_id = upload_data["assessment_id"]

if not fields.get("key"):
    raise ValueError("Django did not provide an S3 object key.")

# 2. Upload the actual video to S3
with open(video_path, "rb") as video:
    files = {
        "file": (
            os.path.basename(video_path),
            video,
            "video/mp4",
        )
    }

    s3_response = requests.post(
        upload_url,
        data=fields,
        files=files,
        timeout=300,
    )

print("S3 upload status:", s3_response.status_code)

if s3_response.status_code != 204:
    print("S3 error response:", s3_response.text)
    raise SystemExit("S3 upload failed.")

print("Video successfully uploaded to S3!")

# 3. Tell Django to verify and complete the assessment
complete_response = requests.post(
    f"{DJANGO_URL}/api/v1/assessments/{assessment_id}/complete/",
    headers={
        "Authorization": f"Bearer {TOKEN}",
    },
    timeout=30,
)

print("Assessment completion status:", complete_response.status_code)
print("Response:", complete_response.text)
