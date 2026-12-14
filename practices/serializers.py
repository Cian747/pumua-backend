
from rest_framework import serializers

from .models import PracticeCategory, Technique


class PracticeCategorySerializer(serializers.ModelSerializer):
    technique_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = PracticeCategory
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "image",
            "technique_count",
            "display_order",
        ]


class TechniqueSummarySerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )
    category_slug = serializers.CharField(
        source="category.slug",
        read_only=True,
    )

    class Meta:
        model = Technique
        fields = [
            "id",
            "name",
            "description",
            "category_name",
            "category_slug",
            "duration_minutes",
        ]


class TechniqueDetailSerializer(serializers.ModelSerializer):
    category = PracticeCategorySerializer(read_only=True)

    class Meta:
        model = Technique
        fields = [
            "id",
            "name",
            "description",
            "category",
            "timing_pattern",
            "duration_minutes",
            "instructions",
        ]


class PracticeCategoryDetailSerializer(serializers.ModelSerializer):
    techniques = TechniqueSummarySerializer(
        many=True,
        read_only=True,
    )

    class Meta:
        model = PracticeCategory
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "image",
            "techniques",
        ]
