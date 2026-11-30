
import uuid

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import Assessment
from .storage import (
    get_s3_client,
    get_assessment_bucket,
    generate_assessment_upload,
    ALLOWED_VIDEO_TYPES,
    MAX_VIDEO_SIZE,
)

import logging
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class AssessmentUploadRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role != "participant":
            return Response(
                {"error": "Only participants can submit assessments."},
                status=status.HTTP_403_FORBIDDEN,
            )

        content_type = request.data.get("content_type")
        file_size = request.data.get("file_size")

        if content_type not in ALLOWED_VIDEO_TYPES:
            return Response(
                {"error": "Unsupported video format."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            file_size = int(file_size)
        except (TypeError, ValueError):
            return Response(
                {"error": "A valid file size is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if file_size <= 0 or file_size > MAX_VIDEO_SIZE:
            return Response(
                {"error": "Video must be between 1 byte and 250 MB."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        key = (
            f"assessments/{request.user.id}/"
            f"{uuid.uuid4()}.video"
        )

        assessment = Assessment.objects.create(
            participant=request.user,
            video_key=key,
            status=Assessment.Status.PENDING,
        )

        try:
            upload_data = generate_assessment_upload(
                key,
                content_type,
            )
        except Exception:
            assessment.delete()
            raise

        return Response(
            {
                "assessment_id": str(assessment.id),
                "upload_url": upload_data["url"],
                "fields": upload_data["fields"],
                "expires_in": settings.AWS_S3_UPLOAD_URL_EXPIRY,
            },
            status=status.HTTP_201_CREATED,
        )


class AssessmentUploadCompleteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        assessment = get_object_or_404(
            Assessment,
            pk=pk,
            participant=request.user,
        )

        if assessment.status != Assessment.Status.PENDING:
            return Response(
                {"error": "This assessment is not awaiting an upload."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        s3 = get_s3_client()

        try:
            uploaded_file = s3.head_object(
                Bucket=get_assessment_bucket(),
                Key=assessment.video_key,
            )

        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code", "Unknown")
            request_id = exc.response.get("ResponseMetadata", {}).get("RequestId")

            logger.error(
                "Assessment video verification failed. "
                "Assessment ID: %s | S3 error: %s | Request ID: %s",
                assessment.id,
                error_code,
                request_id,
            )

            if error_code in ["404", "NoSuchKey", "NotFound"]:
                message = "Video not found in storage. Please upload it again."
            elif error_code in ["403", "AccessDenied"]:
                message = "Storage permission denied. Please contact support."
            else:
                message = "Video verification failed. Please try again."

            return Response(
                {"error": message},
                status=status.HTTP_400_BAD_REQUEST,
            )
        file_size = uploaded_file["ContentLength"]
        content_type = uploaded_file.get("ContentType")

        if (
            file_size <= 0
            or file_size > MAX_VIDEO_SIZE
            or content_type not in ALLOWED_VIDEO_TYPES
        ):
            return Response(
                {"error": "Uploaded video failed validation."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        assessment.status = Assessment.Status.SUBMITTED
        assessment.save(update_fields=["status"])

        return Response(
            {
                "message": "Assessment video submitted successfully.",
                "assessment_id": str(assessment.id),
                "status": assessment.status,
            },
            status=status.HTTP_200_OK,
        )
