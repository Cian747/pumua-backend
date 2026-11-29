from rest_framework import serializers

from .models import (
    WellbeingProfile,
    KnowledgeQuestion,
    KnowledgeAttempt,
)

class WellbeingProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = WellbeingProfile
        fields = [
            "id",
            "goals",
            "breathing_experience",
            "preferred_duration",
            "sleep_quality",
            "stress_level",
            "previous_experience",
            "completed_at",
        ]
        read_only_fields = ["id", "completed_at"]

    def validate_goals(self, value):
        if not isinstance(value, list) or not value:
            raise serializers.ValidationError(
                "Select at least one wellbeing goal."
            )

        allowed_goals = {
            choice[0] for choice in WellbeingProfile.Goals.choices
        }

        if len(value) != len(set(value)):
            raise serializers.ValidationError(
                "Duplicate goals are not allowed."
            )

        invalid_goals = set(value) - allowed_goals

        if invalid_goals:
            raise serializers.ValidationError(
                f"Invalid goals: {', '.join(invalid_goals)}"
            )

        return value


class KnowledgeQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = KnowledgeQuestion
        fields = ["id", "question", "options", "topic"]


class KnowledgeAnswerSerializer(serializers.Serializer):
    question_id = serializers.UUIDField()
    selected_option = serializers.IntegerField(min_value=0)


class KnowledgeAttemptSubmitSerializer(serializers.Serializer):
    answers = KnowledgeAnswerSerializer(many=True)

    def validate_answers(self, value):
        if not value:
            raise serializers.ValidationError(
                "Submit at least one answer."
            )

        question_ids = [answer["question_id"] for answer in value]

        if len(question_ids) != len(set(question_ids)):
            raise serializers.ValidationError(
                "A question can only be answered once."
            )

        questions = KnowledgeQuestion.objects.filter(
            id__in=question_ids,
            is_active=True,
        )

        if questions.count() != len(question_ids):
            raise serializers.ValidationError(
                "One or more questions are invalid or inactive."
            )

        question_map = {question.id: question for question in questions}

        for answer in value:
            question = question_map[answer["question_id"]]

            if answer["selected_option"] >= len(question.options):
                raise serializers.ValidationError(
                    f"Invalid option for question: {question.id}"
                )

        return value


class KnowledgeAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = KnowledgeAttempt
        fields = [
            "id",
            "score",
            "total_questions",
            "percentage",
            "answers",
            "recommendations",
            "completed_at",
        ]
        read_only_fields = fields