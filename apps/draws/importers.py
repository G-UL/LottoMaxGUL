"""Read lotto_max_draws.csv and import it.

Safe to run repeatedly: date is the unique key, unchanged draws are skipped and
changed draws are updated (see docs/DATA.md for the CSV columns).
"""
# Python
from datetime import date
import csv

# Django
from django.db import transaction

# App
from apps.draws.eras import era_for
from apps.draws.models import (LottoMaxDraw,
                               LottoMaxNumber)


# The exact header of lotto_max_draws.csv. Anything else is an error: never guess columns.
LOTTO_MAX_COLUMNS = ["draw_date",
                     "day_of_week",
                     "n1",
                     "n2",
                     "n3",
                     "n4",
                     "n5",
                     "n6",
                     "n7",
                     "bonus",
                     "ball_pool",
                     "source"]
MAIN_COLUMNS = LOTTO_MAX_COLUMNS[2:9]


class CsvFormatError(ValueError):
    """The CSV does not have the expected columns or disagrees with eras.py."""


def read_lotto_max_csv(path):
    """Return one dict per draw: date, main (7 sorted numbers), bonus and source."""

    with open(path,
              newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if (reader.fieldnames != LOTTO_MAX_COLUMNS):

            raise CsvFormatError(f"Unexpected columns in {path}: {reader.fieldnames}")

        rows = [parse_row(raw) for raw in reader]

    return rows


def parse_row(raw):
    """Turn one CSV row into a dict, checking ball_pool against eras.py."""

    draw_date = date.fromisoformat(raw["draw_date"])
    ball_pool = int(raw["ball_pool"])
    if (era_for(draw_date) != ball_pool):

        raise CsvFormatError(f"{draw_date}: ball_pool is {ball_pool}, "
                             f"but eras.py says {era_for(draw_date)}")

    return {"date": draw_date,
            "main": sorted(int(raw[column]) for column in MAIN_COLUMNS),
            "bonus": int(raw["bonus"]),
            "source": raw["source"]}


def import_draws(rows):
    """Create new draws, update changed ones, skip unchanged ones.

    Returns the number of draws per outcome: created, updated, unchanged.
    """

    existing = {draw.date: draw
                for draw in LottoMaxDraw.objects.prefetch_related("numbers")}
    counts = {"created": 0,
              "updated": 0,
              "unchanged": 0}
    with transaction.atomic():
        for row in rows:
            outcome = classify(existing.get(row["date"]),
                               row)
            counts[outcome] += 1
            if (outcome != "unchanged"):
                save_draw(row)

    return counts


def classify(draw,
             row):
    """Return "created", "updated" or "unchanged" for one CSV row."""

    if (draw is None):

        return "created"

    stored = [number.number for number in draw.numbers.all()]
    if (draw.source == row["source"] and
        stored == row["main"] + [row["bonus"]]):

        return "unchanged"

    return "updated"


def save_draw(row):
    """Create or update one draw and replace its 8 numbers."""

    draw, _ = LottoMaxDraw.objects.update_or_create(date=row["date"],
                                                    defaults={"source": row["source"]})
    draw.numbers.all().delete()
    numbers = [LottoMaxNumber(draw=draw,
                              number=number,
                              position=position)
               for position, number in enumerate(row["main"],
                                                 start=1)]
    numbers.append(LottoMaxNumber(draw=draw,
                                  is_bonus=True,
                                  number=row["bonus"]))
    LottoMaxNumber.objects.bulk_create(numbers)
