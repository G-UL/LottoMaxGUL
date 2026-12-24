"""Abstract bases shared by every game (no tables).

Keep these minimal: rules that differ between games (number ranges, bonus pools,
constraints) belong in the concrete models, e.g. lottomax.py.
"""
# Django
from django.db import models


class Draw(models.Model):
    """One draw of any game."""

    date = models.DateField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


    class Meta:

        abstract = True
        ordering = ["-date"]


    def __str__(self):

        return self.date.isoformat()


class DrawNumber(models.Model):
    """One drawn number of any game.

    Concrete subclasses add the ForeignKey to their draw model.
    """

    number = models.PositiveSmallIntegerField(db_index=True)
    position = models.PositiveSmallIntegerField(blank=True,
                                                null=True)


    class Meta:

        abstract = True
        ordering = [models.F("position").asc(nulls_last=True)]
