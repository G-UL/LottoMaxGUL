"""Lotto Max API views: DRF APIViews only (see docs/SPEC.md, "REST API")."""
# Python
from datetime import date

# Package
from rest_framework import generics
from rest_framework.exceptions import (NotFound,
                                       ValidationError)

# App
from apps.draws.api.serializers import LottoMaxDrawSerializer
from apps.draws.eras import ERAS
from apps.draws.models import LottoMaxDraw


def parse_era(value):
    """Return value as an era (49, 50 or 52), or raise a 400 error."""

    if (value not in [str(era) for era in ERAS]):

        raise ValidationError({"era": f"Must be one of {', '.join(str(era) for era in ERAS)}."})

    return int(value)


def parse_date(name,
               value):
    """Return value (YYYY-MM-DD) as a date, or raise a 400 error for the parameter name."""

    try:

        return date.fromisoformat(value)

    except ValueError:

        raise ValidationError({name: "Use the format YYYY-MM-DD."})


class DrawListView(generics.ListAPIView):
    """GET /api/lotto-max/draws/?era=&from=&to=&page= (newest first, paginated)."""

    serializer_class = LottoMaxDrawSerializer


    def get_queryset(self):

        params = self.request.query_params
        draws = LottoMaxDraw.objects.prefetch_related("numbers")
        if ("era" in params):
            draws = draws.filter(era=parse_era(params["era"]))

        start = (parse_date("from",
                            params["from"]) if ("from" in params) else None)
        end = (parse_date("to",
                          params["to"]) if ("to" in params) else None)
        if (start and end and end < start):

            raise ValidationError({"to": "Must not be before from."})

        # "from" is inclusive: keep every draw that is not before start.
        if (start):
            draws = draws.exclude(date__lt=start)

        if (end):
            draws = draws.filter(date__lte=end)

        return draws


class LatestDrawView(generics.RetrieveAPIView):
    """GET /api/lotto-max/draws/latest/ (404 when there are no draws yet)."""

    serializer_class = LottoMaxDrawSerializer


    def get_object(self):

        draw = LottoMaxDraw.objects.prefetch_related("numbers").first()
        if (draw is None):

            raise NotFound("No draws yet. Run import_kaggle first.")

        return draw
