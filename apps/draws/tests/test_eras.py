# Python
from datetime import date

# Django
from django.test import SimpleTestCase

# App
from apps.draws.eras import era_for


class EraForTests(SimpleTestCase):

    def test_boundaries(self):

        cases = [
            ("2009-09-25",
             49),   # first draw
            ("2019-05-10",
             49),   # last 1-49 draw
            ("2019-05-13",
             49),
            ("2019-05-14",
             50),   # first 1-50 draw
            ("2026-04-10",
             50),   # last 1-50 draw
            ("2026-04-13",
             50),
            ("2026-04-14",
             52),   # first 1-52 draw
            ("2026-12-18",
             52),
        ]
        for draw_date, expected in cases:
            with self.subTest(draw_date=draw_date):
                self.assertEqual(era_for(date.fromisoformat(draw_date)),
                                 expected)


    def test_before_first_draw(self):

        with self.assertRaises(ValueError):
            era_for(date.fromisoformat("2009-09-24"))
