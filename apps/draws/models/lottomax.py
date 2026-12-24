"""Lotto Max models: one LottoMaxDraw with 8 LottoMaxNumber rows (7 main + 1 bonus)."""
# Django
from django.db import models

# App
from apps.draws.eras import (ERAS,
                             era_for)
from apps.draws.models.base import (Draw,
                                    DrawNumber)


# Main numbers have positions 1-7 (sorted order); the bonus has no position.
MAIN_POSITIONS = (1,
                  7)
# Widest range of any era; the per-era range (49/50/52) is checked by validate_draws.
NUMBER_RANGE = (1,
                52)


class LottoMaxDraw(Draw):
    """One Lotto Max draw (main draw only, no MaxMillions)."""

    era = models.PositiveSmallIntegerField(db_index=True,
                                           editable=False)
    source = models.CharField(blank=True,
                              max_length=32)


    class Meta(Draw.Meta):

        constraints = [
            models.CheckConstraint(condition=models.Q(era__in=ERAS),
                                   name="lottomax_draw_era_valid"),
        ]
        verbose_name = "Lotto Max draw"


    def save(self,
             *args,
             **kwargs):

        # era always follows the date (see eras.py)
        self.era = era_for(self.date)
        super().save(*args,
                     **kwargs)


class LottoMaxNumber(DrawNumber):
    """One number of a Lotto Max draw: a main number (position 1-7) or the bonus."""

    draw = models.ForeignKey(LottoMaxDraw,
                             on_delete=models.CASCADE,
                             related_name="numbers")
    is_bonus = models.BooleanField(default=False)


    class Meta(DrawNumber.Meta):

        constraints = [
            # Also guarantees the bonus is not one of the main numbers.
            models.UniqueConstraint(fields=["draw",
                                            "number"],
                                    name="lottomax_number_unique_per_draw"),
            models.UniqueConstraint(fields=["draw",
                                            "position"],
                                    name="lottomax_position_unique_per_draw"),
            models.UniqueConstraint(condition=models.Q(is_bonus=True),
                                    fields=["draw"],
                                    name="lottomax_one_bonus_per_draw"),
            models.CheckConstraint(condition=models.Q(number__range=NUMBER_RANGE),
                                   name="lottomax_number_in_range"),
            # position__isnull=False is needed: in SQL, NULL BETWEEN 1 AND 7 is
            # NULL (not FALSE), and a CHECK only rejects FALSE.
            models.CheckConstraint(condition=(models.Q(is_bonus=False,
                                                       position__isnull=False,
                                                       position__range=MAIN_POSITIONS) |
                                              models.Q(is_bonus=True,
                                                       position__isnull=True)),
                                   name="lottomax_position_matches_kind"),
        ]
        verbose_name = "Lotto Max number"
