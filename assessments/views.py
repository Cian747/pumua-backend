
import uuid

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from django.db import transaction
from django.utils import timezone
from .models import Assessment, CoachFeedback
from .serializers import CoachFeedbackSerializer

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
class CoachAssessmentQueueView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role not in ["coach", "admin"]:
            return Response(
                {"error": "You are not authorised to access this queue."},
                status=status.HTTP_403_FORBIDDEN,
            )

        assessments = (
            Assessment.objects
            .filter(
                status__in=[
                    Assessment.Status.SUBMITTED,
                    Assessment.Status.UNDER_REVIEW,
                ]
            )
            .select_related("participant")
            .order_by("submitted_at")
        )

        results = [
            {
                "id": str(assessment.id),
                "participant_id": str(assessment.participant.id),
                "participant_email": assessment.participant.email,
                "status": assessment.status,
                "submitted_at": assessment.submitted_at,
            }
            for assessment in assessments
        ]

        return Response(results, status=status.HTTP_200_OK)


class CoachAssessmentVideoView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if request.user.role not in ["coach", "admin"]:
            return Response(
                {"error": "You are not authorised to view assessments."},
                status=status.HTTP_403_FORBIDDEN,
            )

        assessment = get_object_or_404(
            Assessment,
            pk=pk,
        )

        if assessment.status not in [
            Assessment.Status.SUBMITTED,
            Assessment.Status.UNDER_REVIEW,
        ]:
            return Response(
                {"error": "This assessment is not available for review."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        s3 = get_s3_client()

        try:
            video_url = s3.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": get_assessment_bucket(),
                    "Key": assessment.video_key,
                },
                ExpiresIn=settings.AWS_S3_DOWNLOAD_URL_EXPIRY,
            )

        except ClientError:
            logger.exception(
                "Could not generate assessment video URL: %s",
                assessment.id,
            )
            return Response(
                {"error": "Could not retrieve assessment video."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        if assessment.status == Assessment.Status.SUBMITTED:
            assessment.status = Assessment.Status.UNDER_REVIEW
            assessment.save(update_fields=["status"])

        return Response(
            {
                "assessment_id": str(assessment.id),
                "participant_email": assessment.participant.email,
                "status": assessment.status,
                "video_url": video_url,
                "expires_in": settings.AWS_S3_DOWNLOAD_URL_EXPIRY,
            },
            status=status.HTTP_200_OK,
        )



class CoachFeedbackSubmitView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if request.user.role not in ["coach", "admin"]:
            return Response(
                {"error": "You are not authorised to submit feedback."},
                status=status.HTTP_403_FORBIDDEN,
            )

        assessment = get_object_or_404(
            Assessment,
            pk=pk,
        )

        if assessment.status != Assessment.Status.UNDER_REVIEW:
            return Response(
                {"error": "This assessment is not currently under review."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = CoachFeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        decision = serializer.validated_data["decision"]

        status_mapping = {
            CoachFeedback.Decisions.APPROVED:
                Assessment.Status.APPROVED,

            CoachFeedback.Decisions.FEEDBACK:
                Assessment.Status.FEEDBACK_SENT,

            CoachFeedback.Decisions.RESUBMISSION:
                Assessment.Status.RESUBMISSION,
        }

        with transaction.atomic():
            feedback = serializer.save(
                assessment=assessment,
                coach=request.user,
            )

            assessment.status = status_mapping[decision]
            assessment.reviewed_at = timezone.now()

            assessment.save(
                update_fields=["status", "reviewed_at"]
            )

        return Response(
            {
                "message": "Coach feedback submitted successfully.",
                "assessment_id": str(assessment.id),
                "feedback_id": str(feedback.id),
                "decision": feedback.decision,
                "status": assessment.status,
            },
            status=status.HTTP_201_CREATED,
        )

class ParticipantAssessmentHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != "participant":
            return Response(
                {"error": "Only participants can access this history."},
                status=status.HTTP_403_FORBIDDEN,
            )

        assessments = (
            Assessment.objects
            .filter(participant=request.user)
            .prefetch_related("feedback__coach")
            .order_by("-submitted_at")
        )

        results = []

        for assessment in assessments:
            feedback_items = assessment.feedback.all()

            results.append({
                "id": str(assessment.id),
                "status": assessment.status,
                "submitted_at": assessment.submitted_at,
                "reviewed_at": assessment.reviewed_at,
                "feedback": [
                    {
                        "coach": item.coach.email,
                        "note": item.note,
                        "decision": item.decision,
                    }
                    for item in feedback_items
                ],
            })

        return Response(results, status=status.HTTP_200_OK)

