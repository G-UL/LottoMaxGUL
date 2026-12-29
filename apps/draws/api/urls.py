"""Lotto Max API routes, mounted at /api/lotto-max/ (see docs/SPEC.md)."""
# Django
from django.urls import path

# App
from apps.draws.api.apiviews import (CheckView,
                                     CompanionsView,
                                     DrawListView,
                                     FrequencyView,
                                     GapsView,
                                     LatestDrawView,
                                     OddsView,
                                     PairsView,
                                     SummaryView)


app_name = "lottomax"

# Endpoints are added here one by one (draws, latest, stats, check).
urlpatterns = [
    path("draws/",
         DrawListView.as_view(),
         name="draw-list"),
    path("draws/latest/",
         LatestDrawView.as_view(),
         name="draw-latest"),
    path("stats/companions/",
         CompanionsView.as_view(),
         name="stats-companions"),
    path("stats/frequency/",
         FrequencyView.as_view(),
         name="stats-frequency"),
    path("stats/gaps/",
         GapsView.as_view(),
         name="stats-gaps"),
    path("stats/odds/",
         OddsView.as_view(),
         name="stats-odds"),
    path("stats/pairs/",
         PairsView.as_view(),
         name="stats-pairs"),
    path("stats/summary/",
         SummaryView.as_view(),
         name="stats-summary"),
    path("check/",
         CheckView.as_view(),
         name="check"),
]
