from django.db import transaction
from django.utils import timezone

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError

from .models import (
    WellbeingProfile,
    KnowledgeQuestion,
    KnowledgeAttempt,
)
from .serializers import (
    WellbeingProfileSerializer,
    KnowledgeQuestionSerializer,
    KnowledgeAttemptSubmitSerializer,
    KnowledgeAttemptSerializer,
)


class WellbeingProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        profile = WellbeingProfile.objects.filter(
            user=request.user
        ).first()

        if not profile:
            return Response({
                "completed": False,
                "profile": None,
            })

        return Response({
            "completed": profile.completed_at is not None,
            "profile": WellbeingProfileSerializer(profile).data,
        })

    def post(self, request):
        profile = WellbeingProfile.objects.filter(
            user=request.user
        ).first()

        serializer = WellbeingProfileSerializer(
            instance=profile,
            data=request.data,
            partial=profile is not None,
        )
        serializer.is_valid(raise_exception=True)

        serializer.save(
            user=request.user,
            completed_at=timezone.now(),
        )

        return Response(
            {
                "detail": "Wellbeing questionnaire saved.",
                "completed": True,
                "profile": serializer.data,
            },
            status=status.HTTP_200_OK if profile else status.HTTP_201_CREATED,
        )


class KnowledgeQuestionListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = KnowledgeQuestionSerializer

    def get_queryset(self):
        return KnowledgeQuestion.objects.filter(
            is_active=True
        ).order_by("created_at")


class KnowledgeAttemptSubmitView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = KnowledgeAttemptSubmitSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        submitted_answers = serializer.validated_data["answers"]

        question_ids = [
            answer["question_id"] for answer in submitted_answers
        ]

        questions = KnowledgeQuestion.objects.select_for_update().filter(
            id__in=question_ids,
            is_active=True,
        )

        question_map = {
            question.id: question for question in questions
        }

        if len(question_map) != len(submitted_answers):
            raise ValidationError(
                "One or more questions are no longer available."
            )

        score = 0
        answer_results = []
        missed_topics = set()

        for answer in submitted_answers:
            question = question_map[answer["question_id"]]
            selected = answer["selected_option"]
            is_correct = selected == question.correct_answer

            if is_correct:
                score += 1
            else:
                missed_topics.add(question.topic)

            answer_results.append({
                "question_id": str(question.id),
                "question": question.question,
                "selected_option": selected,
                "correct_option": question.correct_answer,
                "is_correct": is_correct,
                "explanation": question.explanation,
            })

        total = len(submitted_answers)
        percentage = round((score / total) * 100)

        attempt = KnowledgeAttempt.objects.create(
            user=request.user,
            score=score,
            total_questions=total,
            percentage=percentage,
            answers=answer_results,
            recommendations=sorted(missed_topics),
            completed_at=timezone.now(),
        )

        return Response(
            {
                "detail": "Knowledge quiz submitted successfully.",
                "result": KnowledgeAttemptSerializer(attempt).data,
            },
            status=status.HTTP_201_CREATED,
        )


class KnowledgeAttemptHistoryView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = KnowledgeAttemptSerializer

    def get_queryset(self):
        return KnowledgeAttempt.objects.filter(
            user=self.request.user
        ).order_by("-completed_at")