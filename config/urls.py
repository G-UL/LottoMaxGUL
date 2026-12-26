"""URL configuration: the admin and the Lotto Max API (see docs/SPEC.md)."""
# Django
from django.contrib import admin
from django.urls import (include,
                         path)


urlpatterns = [
    path("admin/",
         admin.site.urls),
    path("api/lotto-max/",
         include("apps.draws.api.urls")),
]
