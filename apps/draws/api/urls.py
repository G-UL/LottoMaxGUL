"""Lotto Max API routes, mounted at /api/lotto-max/ (see docs/SPEC.md)."""
# Django
from django.urls import path

# App
from apps.draws.api.apiviews import (DrawListView,
                                     FrequencyView,
                                     LatestDrawView)


app_name = "lottomax"

# Endpoints are added here one by one (draws, latest, stats, check).
urlpatterns = [
    path("draws/",
         DrawListView.as_view(),
         name="draw-list"),
    path("draws/latest/",
         LatestDrawView.as_view(),
         name="draw-latest"),
    path("stats/frequency/",
         FrequencyView.as_view(),
         name="stats-frequency"),
]
