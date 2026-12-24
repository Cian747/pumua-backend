
from rest_framework import serializers

from .models import SessionLog, MonthlyGoal


class SessionLogSerializer(serializers.ModelSerializer):
    technique_name = serializers.CharField(
        source="technique.name",
        read_only=True
    )
    category_name = serializers.CharField(
        source="technique.category.name",
        read_only=True
    )

    class Meta:
        model = SessionLog
        fields = [
            "id",
            "session_reference",
            "technique",
            "technique_name",
            "category_name",
            "started_at",
            "completed_at",
            "duration_seconds",
            "completed",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "session_reference",
            "technique_name",
            "category_name",
            "started_at",
            "completed_at",
            "duration_seconds",
            "completed",
            "created_at",
        ]


class SessionStartSerializer(serializers.Serializer):
    technique_id = serializers.UUIDField()

    def validate_technique_id(self, value):
        from practices.models import Technique

        exists = Technique.objects.filter(
            id=value,
            is_active=True,
            category__is_active=True
        ).exists()

        if not exists:
            raise serializers.ValidationError(
                "The selected breathing technique is unavailable."
            )

        return value


class MonthlyGoalSerializer(serializers.ModelSerializer):
    class Meta:
        model = MonthlyGoal
        fields = [
            "id",
            "year",
            "month",
            "target_sessions",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_year(self, value):
        if not 2000 <= value <= 2100:
            raise serializers.ValidationError(
                "Year must be between 2000 and 2100."
            )
        return value

    def validate_month(self, value):
        if not 1 <= value <= 12:
            raise serializers.ValidationError(
                "Month must be between 1 and 12."
            )
        return value

    def validate_target_sessions(self, value):
        if not 1 <= value <= 1000:
            raise serializers.ValidationError(
                "Monthly goal must be between 1 and 1000 sessions."
            )
        return value
