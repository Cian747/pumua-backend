
from rest_framework import serializers
from .models import CoachFeedback


class CoachFeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = CoachFeedback
        fields = [
            "id",
            "assessment",
            "coach",
            "note",
            "decision",
        ]
        read_only_fields = ["id", "assessment", "coach"]

    def validate_note(self, value):
        if not value.strip():
            raise serializers.ValidationError(
                "Feedback notes cannot be empty."
            )
        return value.strip()
