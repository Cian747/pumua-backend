
from django.urls import path

from .views import (
    PracticeCategoryListView,
    PracticeCategoryDetailView,
    TechniqueListView,
    TechniqueDetailView,
)

urlpatterns = [
    path("practices/categories/",PracticeCategoryListView.as_view(),name="practice-category-list",),
    path("practices/categories/<slug:slug>/",PracticeCategoryDetailView.as_view(),name="practice-category-detail",),
    path("practices/techniques/",TechniqueListView.as_view(),name="technique-list",),
    path("practices/techniques/<uuid:pk>/",TechniqueDetailView.as_view(),name="technique-detail",),
]
