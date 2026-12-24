"""Checks for the imported Lotto Max draws (see docs/DATA.md, "What we verified").

Every function returns a list of problems as readable strings; an empty list means
all is well.
"""
# Python
from datetime import (date,
                      timedelta)
import csv

# App
from apps.draws.eras import (ERA_50_START,
                             era_for)


MAIN_COUNT = 7
MISSING_COLUMNS = ["game",
                   "draw_date",
                   "status",
                   "reason"]
MISSING_GAME = "lotto-max"
ONE_DAY = timedelta(days=1)
TUESDAY = 1
FRIDAY = 4


def read_missing_dates(path):
    """Return the Lotto Max dates listed in missing_draws.csv."""

    with open(path,
              newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if (reader.fieldnames != MISSING_COLUMNS):

            raise ValueError(f"Unexpected columns in {path}: {reader.fieldnames}")

        dates = {date.fromisoformat(row["draw_date"])
                 for row in reader
                 if (row["game"] == MISSING_GAME)}

    return dates


def is_draw_day(day):
    """Friday always; Tuesday too from 2019-05-14."""

    if (day.weekday() == FRIDAY):

        return True

    return (day.weekday() == TUESDAY and
            ERA_50_START <= day)


def check_draw(draw):
    """Check one draw (with its numbers prefetched)."""

    problems = []
    numbers = list(draw.numbers.all())
    main = [number.number for number in numbers if (not number.is_bonus)]
    bonus = [number.number for number in numbers if (number.is_bonus)]
    if (len(main) != MAIN_COUNT):
        problems.append(f"{draw.date}: {len(main)} main numbers (expected {MAIN_COUNT})")

    if (len(set(main)) != len(main)):
        problems.append(f"{draw.date}: duplicate main numbers {main}")

    if (len(bonus) != 1):
        problems.append(f"{draw.date}: {len(bonus)} bonus numbers (expected 1)")
    elif (bonus[0] in main):
        problems.append(f"{draw.date}: bonus {bonus[0]} is also a main number")

    if (draw.era != era_for(draw.date)):
        problems.append(f"{draw.date}: era {draw.era}, but eras.py says {era_for(draw.date)}")

    out_of_range = [number for number in main + bonus if (not 1 <= number <= draw.era)]
    if (out_of_range):
        problems.append(f"{draw.date}: {out_of_range} outside 1-{draw.era}")

    if (not is_draw_day(draw.date)):
        problems.append(f"{draw.date}: {draw.date:%A} is not a draw day")

    return problems


def era_summary(draws):
    """Return {era: {"draws": count, "max": highest number seen}} in era order."""

    summary = {}
    for draw in draws:
        info = summary.setdefault(draw.era,
                                  {"draws": 0,
                                   "max": 0})
        info["draws"] += 1
        info["max"] = max([info["max"]] + [number.number for number in draw.numbers.all()])

    return dict(sorted(summary.items()))


def check_era_maximums(summary):
    """Each era's highest number seen must be the era itself (49, 50 or 52)."""

    return [f"era {era}: highest number seen is {info['max']}, expected {era}"
            for era, info in summary.items()
            if (info["max"] != era)]


def unexplained_gaps(dates,
                     missing_dates):
    """Draw days between the first and last draw with no draw and no missing_draws.csv entry."""

    have = set(dates)
    day = min(have)
    last = max(have)
    problems = []
    while (day <= last):
        if (is_draw_day(day) and
            day not in have and
            day not in missing_dates):
            problems.append(f"{day}: no draw, and not explained in missing_draws.csv")

        day += ONE_DAY

    return problems


def validate(draws,
             missing_dates):
    """Run every check over all draws (numbers prefetched)."""

    problems = []
    for draw in draws:
        problems += check_draw(draw)

    problems += check_era_maximums(era_summary(draws))
    problems += unexplained_gaps([draw.date for draw in draws],
                                 missing_dates)

    return problems
