
from django.urls import path
from .views import (
    AssessmentUploadRequestView,
    AssessmentUploadCompleteView,
)

urlpatterns = [
    path("assessments/uploads/",AssessmentUploadRequestView.as_view(),name="assessment-upload-request",),
    path("assessments/<uuid:pk>/complete/",AssessmentUploadCompleteView.as_view(),name="assessment-upload-complete"),
]
