# Django
from django.test import TestCase

# App
from apps.draws.models import LottoMaxDraw
from apps.draws.tests.factories import (BONUS,
                                        make_draw)


FREQUENCY_URL = "/api/lotto-max/stats/frequency/"
BAD_QUERIES = ["?era=51",
               "?last=0",
               "?last=-3",
               "?last=ten",
               "?include_bonus=yes"]


class FrequencyApiTests(TestCase):

    def setUp(self):

        # Main numbers 1-6 and 49, bonus 7 (see factories.MAIN).
        make_draw("2009-09-25")
        make_draw("2019-05-14")
        make_draw("2026-04-14")


    def get(self,
            query=""):
        """GET the frequency stats and return the JSON body."""

        response = self.client.get(FREQUENCY_URL + query)
        self.assertEqual(response.status_code,
                         200,
                         response.content)

        return response.json()


    def row(self,
            body,
            number):
        """The row for one number."""

        return body["numbers"][number - 1]


    def test_all_eras(self):

        body = self.get()
        self.assertEqual(body["draws"],
                         3)
        self.assertEqual(len(body["numbers"]),
                         52)
        self.assertEqual(self.row(body,
                                  1),
                         {"number": 1,
                          "count": 3,
                          "opportunities": 3,
                          "frequency": 1.0,
                          "expected": round(7 / 49 + 7 / 50 + 7 / 52,
                                            4),
                          "ratio": round(3 / (7 / 49 + 7 / 50 + 7 / 52),
                                         4),
                          "low_sample": True})
        self.assertEqual(self.row(body,
                                  51)["opportunities"],
                         1)


    def test_bonus_excluded_by_default(self):

        self.assertEqual(self.row(self.get(),
                                  BONUS)["count"],
                         0)
        body = self.get("?include_bonus=true")
        self.assertTrue(body["include_bonus"])
        self.assertEqual(self.row(body,
                                  BONUS)["count"],
                         3)


    def test_era_filter(self):

        body = self.get("?era=50")
        self.assertEqual(body["era"],
                         50)
        self.assertEqual(body["draws"],
                         1)
        self.assertEqual(len(body["numbers"]),
                         50)


    def test_last_takes_the_newest_draws(self):

        body = self.get("?last=2")
        self.assertEqual(body["draws"],
                         2)
        # The 1-49 draw is the oldest, so it is left out.
        self.assertEqual(self.row(body,
                                  1)["opportunities"],
                         2)


    def test_bad_parameters(self):

        for query in BAD_QUERIES:
            with self.subTest(query=query):
                self.assertEqual(self.client.get(FREQUENCY_URL + query).status_code,
                                 400)


    def test_no_draws(self):

        LottoMaxDraw.objects.all().delete()
        body = self.get()
        self.assertEqual(body["draws"],
                         0)
        self.assertEqual(body["numbers"],
                         [])
