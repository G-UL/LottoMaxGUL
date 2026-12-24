# Python
from datetime import date

# Django
from django.db import (IntegrityError,
                       transaction)
from django.test import TestCase

# App
from apps.draws.models import (LottoMaxDraw,
                               LottoMaxNumber)


# 2026-12-18 draw: 3 5 8 15 31 33 35, bonus 47
MAIN_NUMBERS = [3,
                5,
                8,
                15,
                31,
                33,
                35]
BONUS = 47
OUT_OF_RANGE = (0,
                53)


class LottoMaxDrawTests(TestCase):

    def test_era_is_set_from_date(self):

        draw = LottoMaxDraw.objects.create(date=date.fromisoformat("2019-05-14"))
        self.assertEqual(draw.era,
                         50)


    def test_era_follows_a_changed_date(self):

        draw = LottoMaxDraw.objects.create(date=date.fromisoformat("2019-05-10"))
        draw.date = date.fromisoformat("2026-04-14")
        draw.save()
        draw.refresh_from_db()
        self.assertEqual(draw.era,
                         52)


    def test_newest_first(self):

        LottoMaxDraw.objects.create(date=date.fromisoformat("2026-12-15"))
        LottoMaxDraw.objects.create(date=date.fromisoformat("2026-12-18"))
        self.assertEqual(str(LottoMaxDraw.objects.first()),
                         "2026-12-18")


class LottoMaxNumberTests(TestCase):

    def setUp(self):

        self.draw = LottoMaxDraw.objects.create(date=date.fromisoformat("2026-12-18"),
                                                source="playnow")
        for position, number in enumerate(MAIN_NUMBERS,
                                          start=1):
            LottoMaxNumber.objects.create(draw=self.draw,
                                          number=number,
                                          position=position)

        LottoMaxNumber.objects.create(draw=self.draw,
                                      is_bonus=True,
                                      number=BONUS)


    def assert_rejected(self, **fields):

        with self.assertRaises(IntegrityError), transaction.atomic():
            LottoMaxNumber.objects.create(draw=self.draw,
                                          **fields)


    def test_valid_draw_sorted_with_bonus_last(self):

        numbers = [n.number for n in self.draw.numbers.all()]
        self.assertEqual(numbers,
                         MAIN_NUMBERS + [BONUS])


    def test_bonus_equal_to_main_number_rejected(self):

        self.draw.numbers.filter(is_bonus=True).delete()
        self.assert_rejected(number=MAIN_NUMBERS[0],
                             is_bonus=True)


    def test_duplicate_position_rejected(self):

        self.assert_rejected(number=50,
                             position=1)


    def test_second_bonus_rejected(self):

        self.assert_rejected(number=50,
                             is_bonus=True)


    def test_number_out_of_range_rejected(self):

        self.draw.numbers.filter(position=7).delete()
        for number in OUT_OF_RANGE:
            with self.subTest(number=number):
                self.assert_rejected(number=number,
                                     position=7)


    def test_main_number_without_position_rejected(self):

        self.draw.numbers.filter(position=7).delete()
        self.assert_rejected(number=50,
                             position=None)


    def test_bonus_with_position_rejected(self):

        self.draw.numbers.filter(is_bonus=True).delete()
        self.assert_rejected(number=50,
                             position=8,
                             is_bonus=True)
