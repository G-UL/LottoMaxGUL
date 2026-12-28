# Django
from django.test import TestCase

# App
from apps.draws.models import LottoMaxDraw
from apps.draws.tests.factories import (BONUS,
                                        make_draw)


FREQUENCY_URL = "/api/lotto-max/stats/frequency/"
GAPS_URL = "/api/lotto-max/stats/gaps/"
ODDS_URL = "/api/lotto-max/stats/odds/"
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


class OddsApiTests(TestCase):

    def test_default_pool_is_52(self):

        body = self.client.get(ODDS_URL).json()
        self.assertEqual(body["pool"],
                         52)
        self.assertEqual(body["picks"],
                         7)
        self.assertEqual(body["combinations"],
                         133_784_560)
        self.assertEqual(len(body["odds"]),
                         8)
        self.assertEqual(body["odds"][0],
                         {"matches": 7,
                          "ways": 1,
                          "probability": 1 / 133_784_560,
                          "one_in": 133_784_560})


    def test_pool_50(self):

        body = self.client.get(ODDS_URL + "?pool=50").json()
        self.assertEqual(body["combinations"],
                         99_884_400)
        self.assertEqual(round(body["odds"][4]["one_in"]),
                         23)


    def test_bad_pool(self):

        for query in ["?pool=51",
                      "?pool=abc"]:
            with self.subTest(query=query):
                response = self.client.get(ODDS_URL + query)
                self.assertEqual(response.status_code,
                                 400)
                self.assertIn("pool",
                              response.json())


class GapsApiTests(TestCase):

    def setUp(self):

        # Main numbers 1-6 and 49, bonus 7 (see factories.MAIN), newest last here.
        make_draw("2009-09-25")
        make_draw("2019-05-14")
        make_draw("2026-04-14",
                  main=[10,
                        11,
                        12,
                        13,
                        14,
                        15,
                        16])


    def get(self,
            query=""):
        """GET the gap stats and return the JSON body."""

        response = self.client.get(GAPS_URL + query)
        self.assertEqual(response.status_code,
                         200,
                         response.content)

        return response.json()


    def test_all_eras(self):

        body = self.get()
        self.assertEqual({key: body[key] for key in ("era",
                                                     "include_bonus",
                                                     "draws",
                                                     "newest")},
                         {"era": None,
                          "include_bonus": False,
                          "draws": 3,
                          "newest": "2026-04-14"})
        self.assertEqual(len(body["numbers"]),
                         52)
        # 1 missed the newest (1-52) draw and was in the 1-50 draw before it.
        row = body["numbers"][0]
        self.assertEqual({key: row[key] for key in ("number",
                                                    "draws_since",
                                                    "last_seen",
                                                    "possible",
                                                    "longest")},
                         {"number": 1,
                          "draws_since": 1,
                          "last_seen": "2019-05-14",
                          "possible": 3,
                          "longest": 1})
        self.assertAlmostEqual(row["chance"],
                               1 - 7 / 52)


    def test_chance_is_not_rounded(self):

        # 52 never appeared: one possible draw, chance 45/52 = 0.86538461...
        row = self.get()["numbers"][51]
        self.assertIsNone(row["draws_since"])
        self.assertEqual(row["chance"],
                         1 - 7 / 52)


    def test_bonus(self):

        # The bonus 7 was in every draw, so it counts as seen in the newest one.
        row = self.get("?include_bonus=true")["numbers"][6]
        self.assertEqual(row["draws_since"],
                         0)
        self.assertAlmostEqual(row["expected_gap"],
                               (1 - 8 / 52) / (8 / 52),
                               places=4)


    def test_era_filter(self):

        body = self.get("?era=50")
        self.assertEqual((body["draws"], body["newest"], len(body["numbers"])),
                         (1,
                          "2019-05-14",
                          50))


    def test_bad_parameters(self):

        for query in ("?era=51",
                      "?include_bonus=yes"):
            with self.subTest(query=query):
                self.assertEqual(self.client.get(GAPS_URL + query).status_code,
                                 400)


    def test_few_queries(self):

        # draws + prefetched numbers, however many draws there are.
        with self.assertNumQueries(2):
            self.get()


    def test_no_draws(self):

        LottoMaxDraw.objects.all().delete()
        body = self.get()
        self.assertEqual((body["draws"], body["newest"], body["numbers"]),
                         (0,
                          None,
                          []))
