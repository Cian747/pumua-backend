from django.db import models
from django.db.models import Count
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from .models import PracticeCategory, Technique
from .serializers import (
    PracticeCategorySerializer,
    PracticeCategoryDetailSerializer,
    TechniqueSummarySerializer,
    TechniqueDetailSerializer,
)


class PracticeCategoryListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        categories = (
            PracticeCategory.objects
            .filter(is_active=True)
            .annotate(
                technique_count=Count(
                    "techniques",
                    filter=models.Q(techniques__is_active=True),
                )
            )
            .order_by("display_order", "name")
        )

        serializer = PracticeCategorySerializer(
            categories,
            many=True,
            context={"request": request},
        )

        return Response(serializer.data)


class PracticeCategoryDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        category = get_object_or_404(
            PracticeCategory.objects.filter(is_active=True),
            slug=slug,
        )

        serializer = PracticeCategoryDetailSerializer(
            category,
            context={"request": request},
        )

        return Response(serializer.data)


class TechniqueListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        techniques = (
            Technique.objects
            .filter(
                is_active=True,
                category__is_active=True,
            )
            .select_related("category")
        )

        category_slug = request.query_params.get("category")

        if category_slug:
            techniques = techniques.filter(
                category__slug=category_slug
            )

        serializer = TechniqueSummarySerializer(
            techniques,
            many=True,
            context={"request": request},
        )

        return Response(serializer.data)


class TechniqueDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        technique = get_object_or_404(
            Technique.objects.filter(
                is_active=True,
                category__is_active=True,
            ).select_related("category"),
            pk=pk,
        )

        serializer = TechniqueDetailSerializer(
            technique,
            context={"request": request},
        )

        return Response(serializer.data)
