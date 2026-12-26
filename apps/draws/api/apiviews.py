"""Lotto Max API views: DRF APIViews only (see docs/SPEC.md, "REST API")."""
# Python
from datetime import date
from math import comb

# Package
from rest_framework import generics
from rest_framework.exceptions import (NotFound,
                                       ValidationError)
from rest_framework.response import Response
from rest_framework.views import APIView

# App
from apps.draws.api.serializers import LottoMaxDrawSerializer
from apps.draws.eras import ERAS
from apps.draws.models import LottoMaxDraw
from apps.draws.stats import (LOW_SAMPLE_EXPECTED,
                              frequency,
                              odds)


DEFAULT_POOL = "52"
MAIN_PICKS = 7
WITH_BONUS_PICKS = 8
BOOLEANS = {"true": True,
            "false": False}


def parse_era(value,
              name="era"):
    """Return value as an era (49, 50 or 52), or raise a 400 error for the parameter name."""

    if (value not in [str(era) for era in ERAS]):

        raise ValidationError({name: f"Must be one of {', '.join(str(era) for era in ERAS)}."})

    return int(value)


def parse_date(name,
               value):
    """Return value (YYYY-MM-DD) as a date, or raise a 400 error for the parameter name."""

    try:

        return date.fromisoformat(value)

    except ValueError:

        raise ValidationError({name: "Use the format YYYY-MM-DD."})


def parse_positive_int(name,
                       value):
    """Return value as a whole number of at least 1, or raise a 400 error."""

    if (not value.isdigit() or int(value) < 1):

        raise ValidationError({name: "Must be a whole number of at least 1."})

    return int(value)


def parse_bool(name,
               value):
    """Return value ("true" or "false") as a bool, or raise a 400 error."""

    if (value.lower() not in BOOLEANS):

        raise ValidationError({name: "Must be true or false."})

    return BOOLEANS[value.lower()]


def rounded(row):
    """Round the float values of a stats row to 4 decimals for the JSON response."""

    return {key: round_float(value) for key, value in row.items()}


def round_float(value):
    """Round a float to 4 decimals; leave other values as they are."""

    if (isinstance(value,
                   float)):

        return round(value,
                     4)

    return value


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


class FrequencyView(APIView):
    """GET /api/lotto-max/stats/frequency/?era=&last=&include_bonus=false

    See docs/SPEC.md, "Frequency": era filters first, then last keeps the newest draws.
    """


    def get(self,
            request):

        params = request.query_params
        era = (parse_era(params["era"]) if ("era" in params) else None)
        last = (parse_positive_int("last",
                                   params["last"]) if ("last" in params) else None)
        include_bonus = parse_bool("include_bonus",
                                   params.get("include_bonus",
                                              "false"))
        draws = LottoMaxDraw.objects.prefetch_related("numbers")
        if (era):
            draws = draws.filter(era=era)

        if (last):
            draws = draws[:last]

        data = [(draw.era,
                 [number.number
                  for number in draw.numbers.all()
                  if (include_bonus or not number.is_bonus)])
                for draw in draws]
        rows = frequency(data,
                         picks=(WITH_BONUS_PICKS if (include_bonus) else MAIN_PICKS))

        return Response({"era": era,
                         "last": last,
                         "include_bonus": include_bonus,
                         "draws": len(data),
                         "low_sample_below": LOW_SAMPLE_EXPECTED,
                         "numbers": [rounded(row) for row in rows]})


class OddsView(APIView):
    """GET /api/lotto-max/stats/odds/?pool=52 (one line, bonus not included)."""


    def get(self,
            request):

        pool = parse_era(request.query_params.get("pool",
                                                  DEFAULT_POOL),
                         name="pool")
        rows = odds(pool,
                    picks=MAIN_PICKS)

        return Response({"pool": pool,
                         "picks": MAIN_PICKS,
                         "combinations": comb(pool,
                                              MAIN_PICKS),
                         "odds": rows})
