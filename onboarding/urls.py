from django.urls import path

from .views import (
    WellbeingProfileView,
    KnowledgeQuestionListView,
    KnowledgeAttemptSubmitView,
    KnowledgeAttemptHistoryView,
)

urlpatterns = [
    path("onboarding/wellbeing/",WellbeingProfileView.as_view(),name="wellbeing-profile"),
    path("onboarding/knowledge/questions/",KnowledgeQuestionListView.as_view(),name="knowledge-questions"),
    path("onboarding/knowledge/submit/",KnowledgeAttemptSubmitView.as_view(),name="knowledge-submit"),
    path("onboarding/knowledge/history/",KnowledgeAttemptHistoryView.as_view(),name="knowledge-history"),
]