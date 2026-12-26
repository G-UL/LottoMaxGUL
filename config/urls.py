"""URL configuration: the admin, the Lotto Max API and the AngularJS page."""
# Django
from django.contrib import admin
from django.urls import (include,
                         path)


urlpatterns = [
    path("admin/",
         admin.site.urls),
    path("api/lotto-max/",
         include("apps.draws.api.urls")),
    path("",
         include("apps.draws.urls")),
]
