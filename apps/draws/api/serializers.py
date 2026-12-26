"""JSON shapes of the Lotto Max API."""
# Package
from rest_framework import serializers

# App
from apps.draws.models import LottoMaxDraw


class LottoMaxDrawSerializer(serializers.ModelSerializer):
    """One draw: {"date", "era", "numbers": [7 sorted], "bonus", "source"}."""

    numbers = serializers.SerializerMethodField()
    bonus = serializers.SerializerMethodField()


    class Meta:

        model = LottoMaxDraw
        fields = ["date",
                  "era",
                  "numbers",
                  "bonus",
                  "source"]


    def get_numbers(self,
                    draw):
        """The 7 main numbers in sorted order (needs numbers prefetched)."""

        return [number.number for number in draw.numbers.all() if (not number.is_bonus)]


    def get_bonus(self,
                  draw):
        """The bonus number, or None when the draw has none."""

        bonuses = [number.number for number in draw.numbers.all() if (number.is_bonus)]

        return (bonuses[0] if (bonuses) else None)
