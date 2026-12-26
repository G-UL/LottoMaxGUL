"""Helpers that create Lotto Max test data."""
# Python
from datetime import date

# App
from apps.draws.models import (LottoMaxDraw,
                               LottoMaxNumber)


# A valid main draw for any era (7 distinct numbers within 1-49).
MAIN = [1,
        2,
        3,
        4,
        5,
        6,
        49]
BONUS = 7


def make_draw(day,
              main=MAIN,
              bonus=BONUS):
    """Create a draw on day (YYYY-MM-DD) and return it with its numbers prefetched."""

    draw = LottoMaxDraw.objects.create(date=date.fromisoformat(day))
    for position, number in enumerate(main,
                                      start=1):
        LottoMaxNumber.objects.create(draw=draw,
                                      number=number,
                                      position=position)

    if (bonus is not None):
        LottoMaxNumber.objects.create(draw=draw,
                                      is_bonus=True,
                                      number=bonus)

    return LottoMaxDraw.objects.prefetch_related("numbers").get(pk=draw.pk)
