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
from apps.draws.stats import (LINE_SIZE,
                              LOW_SAMPLE_EXPECTED,
                              MAX_COMPANION_PICKS,
                              check,
                              companions,
                              frequency,
                              gaps,
                              low_numbers,
                              odds,
                              pairs,
                              summary)


DEFAULT_POOL = "52"
MAIN_PICKS = 7
WITH_BONUS_PICKS = 8
BOOLEANS = {"true": True,
            "false": False}
# Companions: with fewer draws than this in the sample, the page warns that it is noise
# (see docs/SPEC.md, "Companion numbers").
SMALL_SAMPLE_DRAWS = 30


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

    if (not value.isdigit() or
        int(value) < 1):

        raise ValidationError({name: "Must be a whole number of at least 1."})

    return int(value)


def parse_bool(name,
               value):
    """Return value ("true" or "false") as a bool, or raise a 400 error."""

    if (value.lower() not in BOOLEANS):

        raise ValidationError({name: "Must be true or false."})

    return BOOLEANS[value.lower()]


def parse_line(value,
               name="numbers"):
    """Return value as one line: 7 different whole numbers from 1 to 52, sorted.

    Raises a 400 error that says what is wrong. Only JSON whole numbers count: "7", 7.0
    and true are rejected.
    """

    highest = max(ERAS)
    if (not isinstance(value,
                       list)):

        raise ValidationError({name: f"Send a list of {LINE_SIZE} numbers."})

    if (len(value) != LINE_SIZE):

        raise ValidationError({name: f"Send exactly {LINE_SIZE} numbers, not {len(value)}."})

    if (not all(type(number) is int for number in value)):

        raise ValidationError({name: "Every number must be a whole number."})

    if (not all(1 <= number <= highest for number in value)):

        raise ValidationError({name: f"Every number must be from 1 to {highest}."})

    if (len(set(value)) != LINE_SIZE):

        raise ValidationError({name: "The numbers must all be different."})

    return sorted(value)


def parse_picked(value,
                 name="numbers"):
    """Return value ("7,23") as 1 to MAX_COMPANION_PICKS different numbers from 1 to 52,
    sorted, or raise a 400 error that says what is wrong."""

    highest = max(ERAS)
    parts = [part.strip() for part in value.split(",")]
    if (not all(part.isdigit() for part in parts)):

        raise ValidationError({name: "Send whole numbers separated by commas, e.g. 7,23."})

    if (not 1 <= len(parts) <= MAX_COMPANION_PICKS):

        raise ValidationError({name: f"Pick 1 to {MAX_COMPANION_PICKS} numbers, not {len(parts)}."})

    numbers = [int(part) for part in parts]
    if (not all(1 <= number <= highest for number in numbers)):

        raise ValidationError({name: f"Every number must be from 1 to {highest}."})

    if (len(set(numbers)) != len(numbers)):

        raise ValidationError({name: "The numbers must all be different."})

    return sorted(numbers)


def counted_numbers(draw,
                    include_bonus):
    """The numbers of a draw that statistics count: the 7 main ones, plus the bonus
    when include_bonus is true (needs numbers prefetched)."""

    return [number.number
            for number in draw.numbers.all()
            if (include_bonus or
                not number.is_bonus)]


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
        if (start and
            end and
            end < start):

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
                 counted_numbers(draw,
                                 include_bonus))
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


class CheckView(APIView):
    """POST /api/lotto-max/check/ {"numbers": [7 numbers]}

    Compares one line with every past draw: how many draws matched 7, 6, ... 0 numbers
    (with the count expected by chance), and the draws with 3 or more matches.
    Nothing is stored. See docs/SPEC.md, "REST API".
    """


    def post(self,
             request):

        # A JSON body that is not an object (e.g. a bare list) has no "numbers".
        body = (request.data if (isinstance(request.data,
                                            dict)) else {})
        picked = parse_line(body.get("numbers"))
        draws = []
        for draw in LottoMaxDraw.objects.prefetch_related("numbers"):
            main = [number.number for number in draw.numbers.all() if (not number.is_bonus)]
            bonuses = [number.number for number in draw.numbers.all() if (number.is_bonus)]
            draws.append((draw,
                          draw.era,
                          main,
                          (bonuses[0] if (bonuses) else None)))

        summary, hits = check(draws,
                              picked)

        return Response({"numbers": picked,
                         "draws": len(draws),
                         "summary": [rounded(row) for row in summary],
                         "results": [{**LottoMaxDrawSerializer(hit["key"]).data,
                                      "matched": hit["matched"],
                                      "bonus_matched": hit["bonus_matched"]}
                                     for hit in hits]})


class GapsView(APIView):
    """GET /api/lotto-max/stats/gaps/?era=&include_bonus=false

    For every number: draws since it last appeared, its longest gap and the chance of
    a gap that long (see stats.gaps).
    """


    def get(self,
            request):

        params = request.query_params
        era = (parse_era(params["era"]) if ("era" in params) else None)
        include_bonus = parse_bool("include_bonus",
                                   params.get("include_bonus",
                                              "false"))
        draws = LottoMaxDraw.objects.prefetch_related("numbers")
        if (era):
            draws = draws.filter(era=era)

        data = [(draw.date,
                 draw.era,
                 counted_numbers(draw,
                                 include_bonus))
                for draw in draws]
        rows = gaps(data,
                    picks=(WITH_BONUS_PICKS if (include_bonus) else MAIN_PICKS))

        # chance is not rounded: long gaps have tiny chances, like the odds.
        return Response({"era": era,
                         "include_bonus": include_bonus,
                         "draws": len(data),
                         "newest": (data[0][0] if (data) else None),
                         "numbers": [{**rounded(row),
                                      "chance": row["chance"]}
                                     for row in rows]})


class SummaryView(APIView):
    """GET /api/lotto-max/stats/summary/?era=&last=

    Sum, odd/even, low/high and consecutive numbers of the main numbers, each next to
    what chance predicts (see stats.summary). era filters first, then last keeps the
    newest draws, as in FrequencyView.
    """


    def get(self,
            request):

        params = request.query_params
        era = (parse_era(params["era"]) if ("era" in params) else None)
        last = (parse_positive_int("last",
                                   params["last"]) if ("last" in params) else None)
        draws = LottoMaxDraw.objects.prefetch_related("numbers")
        if (era):
            draws = draws.filter(era=era)

        if (last):
            draws = draws[:last]

        data = [(draw.era,
                 counted_numbers(draw,
                                 include_bonus=False))
                for draw in draws]
        result = summary(data)

        return Response({"era": era,
                         "last": last,
                         "draws": len(data),
                         # The highest "low" number of each era in these draws.
                         "low_up_to": {str(draw_era): low_numbers(draw_era)
                                       for draw_era in sorted({draw_era for draw_era, main in data})},
                         "sum": {"average": round_float(result["sum"]["average"]),
                                 "expected_average": round_float(result["sum"]["expected_average"]),
                                 "buckets": [rounded(row) for row in result["sum"]["buckets"]]},
                         "odd": [rounded(row) for row in result["odd"]],
                         "low": [rounded(row) for row in result["low"]],
                         "consecutive": rounded(result["consecutive"])})


class PairsView(APIView):
    """GET /api/lotto-max/stats/pairs/?era=&last=&top=

    How often each pair of numbers was drawn together, next to what chance predicts
    (see stats.pairs). Most often together first; ties go to the higher ratio. top keeps
    only the first N pairs; without it, all pairs are returned (1,326 for 1-52).
    """


    def get(self,
            request):

        params = request.query_params
        era = (parse_era(params["era"]) if ("era" in params) else None)
        last = (parse_positive_int("last",
                                   params["last"]) if ("last" in params) else None)
        top = (parse_positive_int("top",
                                  params["top"]) if ("top" in params) else None)
        draws = LottoMaxDraw.objects.prefetch_related("numbers")
        if (era):
            draws = draws.filter(era=era)

        if (last):
            draws = draws[:last]

        data = [(draw.era,
                 counted_numbers(draw,
                                 include_bonus=False))
                for draw in draws]
        rows = sorted(pairs(data),
                      key=lambda row: (-row["count"],
                                       -row["ratio"],
                                       row["first"],
                                       row["second"]))
        if (top):
            rows = rows[:top]

        return Response({"era": era,
                         "last": last,
                         "top": top,
                         "draws": len(data),
                         "pairs": [rounded(row) for row in rows]})


class CompanionsView(APIView):
    """GET /api/lotto-max/stats/companions/?numbers=7,23&era=&include_bonus=false

    For every other number, how often it was drawn in the draws that had all the picked
    numbers, next to what chance predicts (see stats.companions and docs/SPEC.md,
    "Companion numbers").
    """


    def get(self,
            request):

        params = request.query_params
        if ("numbers" not in params):

            raise ValidationError({"numbers": f"Pick 1 to {MAX_COMPANION_PICKS} numbers, e.g. numbers=7,23."})

        picked = parse_picked(params["numbers"])
        era = (parse_era(params["era"]) if ("era" in params) else None)
        include_bonus = parse_bool("include_bonus",
                                   params.get("include_bonus",
                                              "false"))
        if (era and
            era < picked[-1]):

            raise ValidationError({"numbers": f"{picked[-1]} is not in the 1-{era} era."})

        draws = LottoMaxDraw.objects.prefetch_related("numbers")
        if (era):
            draws = draws.filter(era=era)

        data = [(draw.era,
                 counted_numbers(draw,
                                 include_bonus))
                for draw in draws]
        result = companions(data,
                            picked,
                            picks=(WITH_BONUS_PICKS if (include_bonus) else MAIN_PICKS))

        return Response({"numbers": picked,
                         "era": era,
                         "include_bonus": include_bonus,
                         "draws": len(data),
                         "sample": result["draws"],
                         "small_sample_below": SMALL_SAMPLE_DRAWS,
                         "companions": [rounded(row) for row in result["numbers"]]})
