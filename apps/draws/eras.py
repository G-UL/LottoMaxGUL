"""Lotto Max number ranges (eras) by draw date.

Verified against lotto_max_draws.csv (see docs/DATA.md):
  2009-09-25 .. 2019-05-13  1-49, Friday draws only
  2019-05-14 .. 2026-04-13  1-50, Tuesday and Friday draws
  2026-04-14 ..             1-52, Tuesday and Friday draws
"""
# Python
from datetime import date


FIRST_DRAW = date.fromisoformat("2009-09-25")
ERA_50_START = date.fromisoformat("2019-05-14")
ERA_52_START = date.fromisoformat("2026-04-14")
ERAS = (49,
        50,
        52)


def era_for(draw_date):
    """Return the highest number in play (49, 50 or 52) on draw_date."""

    if (draw_date < FIRST_DRAW):

        raise ValueError(f"Lotto Max did not exist before {FIRST_DRAW}: {draw_date}")

    if (draw_date < ERA_50_START):

        return 49

    if (draw_date < ERA_52_START):

        return 50

    return 52
