"""Django template views only (DRF views live in api/apiviews.py)."""
# Django
from django.views.generic import TemplateView


class IndexView(TemplateView):
    """Serve frontend/index.html, the shell page of the AngularJS app."""

    template_name = "index.html"
