
from django.urls import path

from .views import (
    SessionStartView,
    SessionCompleteView,
    SessionListView,
    SessionDetailView,
    ProgressOverviewView,
    WeeklyProgressView,
    MonthlyProgressView,
    MonthlyGoalView,
)

urlpatterns = [
    # Session tracking
    path("sessions/start/",SessionStartView.as_view(),name="session-start"),
    path("sessions/<uuid:session_reference>/complete/",SessionCompleteView.as_view(),name="session-complete"),
    path("sessions/",SessionListView.as_view(),name="session-list"),
    path("sessions/<uuid:pk>/",SessionDetailView.as_view(),name="session-detail"),

    # Progress
    path("progress/overview/",ProgressOverviewView.as_view(),name="progress-overview"),
    path("progress/weekly/",WeeklyProgressView.as_view(),name="progress-weekly"),
    path("progress/monthly/",MonthlyProgressView.as_view(),name="progress-monthly"),

    # Monthly goals
    path("progress/goals/<int:year>/<int:month>/",MonthlyGoalView.as_view(),name="monthly-goal"),
]
