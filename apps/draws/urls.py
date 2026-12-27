"""Page routes, mounted at / (AngularJS handles the screens after that)."""
# Django
from django.urls import path

# App
from apps.draws.views import IndexView


app_name = "draws"

urlpatterns = [
    path("",
         IndexView.as_view(),
         name="index"),
]
