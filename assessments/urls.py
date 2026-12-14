
from django.urls import path
from .views import (
    AssessmentUploadRequestView,
    AssessmentUploadCompleteView,
    CoachAssessmentQueueView,
    CoachAssessmentVideoView,
    CoachFeedbackSubmitView,
    ParticipantAssessmentHistoryView,
)

urlpatterns = [
    path("assessments/uploads/",AssessmentUploadRequestView.as_view(),name="assessment-upload-request",),
    path("assessments/<uuid:pk>/complete/",AssessmentUploadCompleteView.as_view(),name="assessment-upload-complete"),
    path("assessments/coach/queue/",CoachAssessmentQueueView.as_view(),name="coach-assessment-queue"),
    path("assessments/coach/<uuid:pk>/video/",CoachAssessmentVideoView.as_view(),name="coach-assessment-video",),
    path("assessments/coach/<uuid:pk>/feedback/",CoachFeedbackSubmitView.as_view(),name="coach-feedback-submit",),
    path("assessments/participant/history/",ParticipantAssessmentHistoryView.as_view(),name="participant-assessment-history",),
    path("assessments/my/",ParticipantAssessmentHistoryView.as_view(),name="participant-assessment-history",)

]
