
from datetime import date, timedelta

from django.db import transaction
from django.db.models import Sum, Count
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from practices.models import Technique
from .models import SessionLog, MonthlyGoal
from .serializers import (
    SessionLogSerializer,
    SessionStartSerializer,
    MonthlyGoalSerializer,
)


def participant_only(request):
    return request.user.role == "participant"


def completed_sessions_for(user):
    return SessionLog.objects.filter(
        user=user,
        completed=True
    )


def get_streak(session_dates):
    today = timezone.localdate()

    if today in session_dates:
        current_day = today
    elif today - timedelta(days=1) in session_dates:
        current_day = today - timedelta(days=1)
    else:
        return 0

    streak = 0

    while current_day in session_dates:
        streak += 1
        current_day -= timedelta(days=1)

    return streak


class SessionStartView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if not participant_only(request):
            return Response(
                {"error": "Only participants can start sessions."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = SessionStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        technique = get_object_or_404(
            Technique.objects.select_related("category"),
            id=serializer.validated_data["technique_id"],
            is_active=True,
            category__is_active=True
        )

        session = SessionLog.objects.create(
            user=request.user,
            technique=technique,
            started_at=timezone.now(),
            completed=False
        )

        return Response(
            {
                "message": "Session started successfully.",
                "session_reference": str(session.session_reference),
                "technique": technique.name,
                "started_at": session.started_at,
                "completed": session.completed
            },
            status=status.HTTP_201_CREATED
        )


class SessionCompleteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, session_reference):
        if not participant_only(request):
            return Response(
                {"error": "Only participants can complete sessions."},
                status=status.HTTP_403_FORBIDDEN
            )

        with transaction.atomic():
            session = get_object_or_404(
                SessionLog.objects.select_for_update(),
                session_reference=session_reference,
                user=request.user
            )

            if session.completed:
                return Response(
                    {"error": "This session has already been completed."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            completed_at = timezone.now()

            duration = int(
                (completed_at - session.started_at).total_seconds()
            )

            if duration <= 0:
                return Response(
                    {"error": "Session duration must be greater than zero."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            session.completed_at = completed_at
            session.duration_seconds = duration
            session.completed = True

            session.save(
                update_fields=[
                    "completed_at",
                    "duration_seconds",
                    "completed"
                ]
            )

        return Response(
            {
                "message": "Session completed successfully.",
                "session_reference": str(session.session_reference),
                "technique": session.technique.name,
                "duration_seconds": session.duration_seconds,
                "duration_minutes": round(
                    session.duration_seconds / 60, 2
                ),
                "completed_at": session.completed_at,
                "completed": session.completed
            },
            status=status.HTTP_200_OK
        )


class SessionListView(generics.ListAPIView):
    serializer_class = SessionLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if not participant_only(self.request):
            return SessionLog.objects.none()

        return (
            completed_sessions_for(self.request.user)
            .select_related("technique", "technique__category")
            .order_by("-completed_at")
        )


class SessionDetailView(generics.RetrieveAPIView):
    serializer_class = SessionLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if not participant_only(self.request):
            return SessionLog.objects.none()

        return (
            completed_sessions_for(self.request.user)
            .select_related("technique", "technique__category")
        )


class ProgressOverviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not participant_only(request):
            return Response(
                {"error": "Participant access only."},
                status=status.HTTP_403_FORBIDDEN
            )

        sessions = completed_sessions_for(request.user)
        today = timezone.localdate()
        month_start = today.replace(day=1)

        totals = sessions.aggregate(
            total_sessions=Count("id"),
            total_seconds=Sum("duration_seconds")
        )

        month_sessions = sessions.filter(
            completed_at__date__gte=month_start,
            completed_at__date__lte=today
        )

        monthly_count = month_sessions.count()

        goal = MonthlyGoal.objects.filter(
            user=request.user,
            year=today.year,
            month=today.month
        ).first()

        target = goal.target_sessions if goal else 20

        active_dates = set(
            sessions.annotate(
                session_day=TruncDate("completed_at")
            ).values_list("session_day", flat=True).distinct()
        )

        return Response({
            "total_sessions": totals["total_sessions"] or 0,
            "total_minutes": round(
                (totals["total_seconds"] or 0) / 60, 2
            ),
            "current_streak": get_streak(active_dates),
            "monthly_sessions": monthly_count,
            "monthly_goal": target,
            "monthly_goal_progress": round(
                min(monthly_count / target * 100, 100), 2
            ),
        })


class WeeklyProgressView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not participant_only(request):
            return Response(
                {"error": "Participant access only."},
                status=status.HTTP_403_FORBIDDEN
            )

        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=7)

        sessions = completed_sessions_for(request.user).filter(
            completed_at__date__gte=week_start,
            completed_at__date__lt=week_end
        )

        daily_totals = {
            row["day"]: row["total"]
            for row in (
                sessions
                .annotate(day=TruncDate("completed_at"))
                .values("day")
                .annotate(total=Count("id"))
            )
        }

        return Response([
            {
                "date": week_start + timedelta(days=offset),
                "sessions": daily_totals.get(
                    week_start + timedelta(days=offset), 0
                )
            }
            for offset in range(7)
        ])


class MonthlyProgressView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not participant_only(request):
            return Response(
                {"error": "Participant access only."},
                status=status.HTTP_403_FORBIDDEN
            )

        today = timezone.localdate()

        try:
            year = int(request.query_params.get("year", today.year))
            month = int(request.query_params.get("month", today.month))

            if not 2000 <= year <= 2100 or not 1 <= month <= 12:
                raise ValueError

            month_start = date(year, month, 1)

        except (ValueError, TypeError):
            return Response(
                {"detail": "Provide a valid year and month."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if month == 12:
            next_month = date(year + 1, 1, 1)
        else:
            next_month = date(year, month + 1, 1)

        sessions = completed_sessions_for(request.user).filter(
            completed_at__date__gte=month_start,
            completed_at__date__lt=next_month
        )

        daily = (
            sessions
            .annotate(day=TruncDate("completed_at"))
            .values("day")
            .annotate(session_count=Count("id"))
            .order_by("day")
        )

        total_seconds = sessions.aggregate(
            total=Sum("duration_seconds")
        )["total"] or 0

        return Response({
            "year": year,
            "month": month,
            "total_sessions": sessions.count(),
            "total_minutes": round(total_seconds / 60, 2),
            "daily_activity": [
                {
                    "date": row["day"],
                    "sessions": row["session_count"]
                }
                for row in daily
            ]
        })


class MonthlyGoalView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, year, month):
        if not participant_only(request):
            return Response(
                {"error": "Participant access only."},
                status=status.HTTP_403_FORBIDDEN
            )

        if not 2000 <= year <= 2100 or not 1 <= month <= 12:
            return Response(
                {"error": "Invalid year or month."},
                status=status.HTTP_400_BAD_REQUEST
            )

        goal = MonthlyGoal.objects.filter(
            user=request.user,
            year=year,
            month=month
        ).first()

        if not goal:
            return Response(
                {"target_sessions": 20, "configured": False},
                status=status.HTTP_200_OK
            )

        return Response(
            MonthlyGoalSerializer(goal).data,
            status=status.HTTP_200_OK
        )

    def put(self, request, year, month):
        if not participant_only(request):
            return Response(
                {"error": "Participant access only."},
                status=status.HTTP_403_FORBIDDEN
            )

        if not 2000 <= year <= 2100 or not 1 <= month <= 12:
            return Response(
                {"error": "Invalid year or month."},
                status=status.HTTP_400_BAD_REQUEST
            )

        data = request.data.copy()
        data["year"] = year
        data["month"] = month

        with transaction.atomic():
            goal, created = MonthlyGoal.objects.get_or_create(
                user=request.user,
                year=year,
                month=month,
                defaults={"target_sessions": 20}
            )

            serializer = MonthlyGoalSerializer(
                goal,
                data=data,
                partial=True
            )

            serializer.is_valid(raise_exception=True)
            serializer.save()

        return Response(
            serializer.data,
            status=(
                status.HTTP_201_CREATED
                if created else status.HTTP_200_OK
            )
        )
