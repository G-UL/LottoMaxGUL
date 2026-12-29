# Django
from django.test import TestCase

# App
from apps.draws.models import LottoMaxDraw
from apps.draws.tests.factories import (BONUS,
                                        make_draw)


COMPANIONS_URL = "/api/lotto-max/stats/companions/"
FREQUENCY_URL = "/api/lotto-max/stats/frequency/"
GAPS_URL = "/api/lotto-max/stats/gaps/"
ODDS_URL = "/api/lotto-max/stats/odds/"
PAIRS_URL = "/api/lotto-max/stats/pairs/"
SUMMARY_URL = "/api/lotto-max/stats/summary/"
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
        self.assertEqual((body["draws"],
                          body["newest"],
                          len(body["numbers"])),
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
        self.assertEqual((body["draws"],
                          body["newest"],
                          body["numbers"]),
                         (0,
                          None,
                          []))


class SummaryApiTests(TestCase):

    def setUp(self):

        # Main numbers 1-6 and 49 (see factories.MAIN): sum 70, 4 odd, 5-6 in a row.
        make_draw("2009-09-25")
        make_draw("2019-05-14")
        make_draw("2026-04-14",
                  main=[2,
                        4,
                        6,
                        8,
                        30,
                        40,
                        52])


    def get(self,
            query=""):
        """GET the summary stats and return the JSON body."""

        response = self.client.get(SUMMARY_URL + query)
        self.assertEqual(response.status_code,
                         200,
                         response.content)

        return response.json()


    def test_all_eras(self):

        body = self.get()
        self.assertEqual({key: body[key] for key in ("era",
                                                     "last",
                                                     "draws",
                                                     "low_up_to")},
                         {"era": None,
                          "last": None,
                          "draws": 3,
                          "low_up_to": {"49": 24,
                                        "50": 25,
                                        "52": 26}})
        self.assertEqual(body["sum"]["average"],
                         round((70 + 70 + 142) / 3,
                               4))
        self.assertEqual({row["count"]: row["draws"] for row in body["odd"] if (row["draws"])},
                         {0: 1,
                          4: 2})
        self.assertEqual(body["consecutive"]["draws"],
                         2)
        self.assertAlmostEqual(sum(row["expected"] for row in body["low"]),
                               3,
                               places=3)


    def test_bonus_not_counted(self):

        # The bonus 7 would make 5-6-7 and change the sum; it is left out.
        body = self.get("?era=49")
        self.assertEqual(body["sum"]["average"],
                         70)


    def test_era_and_last(self):

        body = self.get("?era=50&last=5")
        self.assertEqual((body["era"], body["last"], body["draws"], body["low_up_to"]),
                         (50,
                          5,
                          1,
                          {"50": 25}))
        body = self.get("?last=1")
        self.assertEqual((body["draws"], body["sum"]["average"]),
                         (1,
                          142))


    def test_bad_parameters(self):

        for query in ("?era=51",
                      "?last=0",
                      "?last=ten"):
            with self.subTest(query=query):
                self.assertEqual(self.client.get(SUMMARY_URL + query).status_code,
                                 400)


    def test_few_queries(self):

        # draws + prefetched numbers, however many draws there are.
        with self.assertNumQueries(2):
            self.get()


    def test_no_draws(self):

        LottoMaxDraw.objects.all().delete()
        body = self.get()
        self.assertEqual((body["draws"], body["low_up_to"], body["sum"]),
                         (0,
                          {},
                          {"average": None,
                           "expected_average": None,
                           "buckets": []}))


class PairsApiTests(TestCase):

    def setUp(self):

        # 1-6 and 49 three times (see factories.MAIN); 10-15 and 51 once, in the 1-52 era.
        make_draw("2009-09-25")
        make_draw("2019-05-14")
        make_draw("2026-04-14")
        make_draw("2026-04-17",
                  main=[10,
                        11,
                        12,
                        13,
                        14,
                        15,
                        51])


    def get(self,
            query=""):
        """GET the pair stats and return the JSON body."""

        response = self.client.get(PAIRS_URL + query)
        self.assertEqual(response.status_code,
                         200,
                         response.content)

        return response.json()


    def test_all_pairs(self):

        body = self.get()
        self.assertEqual({key: body[key] for key in ("era",
                                                     "last",
                                                     "top",
                                                     "draws")},
                         {"era": None,
                          "last": None,
                          "top": None,
                          "draws": 4})
        self.assertEqual(len(body["pairs"]),
                         1326)


    def test_most_often_together_first(self):

        rows = self.get("?top=22")["pairs"]
        # The 21 pairs of 1-6 and 49 came up 3 times; then the pairs that came up once.
        self.assertEqual([row["count"] for row in rows],
                         [3] * 21 + [1])
        self.assertEqual((rows[0]["first"], rows[0]["second"]),
                         (1,
                          2))


    def test_ties_go_to_the_higher_ratio(self):

        # Both came up once: 10-51 in 2 possible draws (1-52 era only), 10-11 in all 4.
        # Fewer chances means a lower expected count, so 10-51 has the higher ratio.
        order = [(row["first"], row["second"]) for row in self.get()["pairs"]]
        self.assertLess(order.index((10, 51)),
                        order.index((10, 11)))


    def test_era_and_last(self):

        body = self.get("?era=52&last=1&top=1")
        self.assertEqual((body["era"],
                          body["last"],
                          body["top"],
                          body["draws"]),
                         (52,
                          1,
                          1,
                          1))
        self.assertEqual(body["pairs"][0],
                         {"first": 10,
                          "second": 11,
                          "count": 1,
                          "opportunities": 1,
                          "expected": round(21 / 1326,
                                            4),
                          "ratio": round(1326 / 21,
                                         4)})


    def test_bad_parameters(self):

        for query in ("?era=51",
                      "?last=0",
                      "?top=0",
                      "?top=all"):
            with self.subTest(query=query):
                self.assertEqual(self.client.get(PAIRS_URL + query).status_code,
                                 400)


    def test_few_queries(self):

        # draws + prefetched numbers, however many draws there are.
        with self.assertNumQueries(2):
            self.get()


    def test_no_draws(self):

        LottoMaxDraw.objects.all().delete()
        body = self.get()
        self.assertEqual((body["draws"],
                          body["pairs"]),
                         (0,
                          []))


class CompanionsApiTests(TestCase):

    def setUp(self):

        # Main numbers 1-6 and 49, bonus 7 (see factories.MAIN), in all three eras;
        # one more 1-52 draw without 1.
        make_draw("2009-09-25")
        make_draw("2019-05-14")
        make_draw("2026-04-14")
        make_draw("2026-04-17",
                  main=[2,
                        10,
                        11,
                        12,
                        13,
                        51,
                        52])


    def get(self,
            query):
        """GET the companion stats and return the JSON body."""

        response = self.client.get(COMPANIONS_URL + query)
        self.assertEqual(response.status_code,
                         200,
                         response.content)

        return response.json()


    def row(self,
            body,
            number):
        """The row for one companion number."""

        return next(row for row in body["companions"] if (row["number"] == number))


    def test_one_number(self):

        body = self.get("?numbers=1")
        self.assertEqual({key: body[key] for key in ("numbers",
                                                     "era",
                                                     "include_bonus",
                                                     "draws",
                                                     "sample",
                                                     "small_sample_below")},
                         {"numbers": [1],
                          "era": None,
                          "include_bonus": False,
                          "draws": 4,
                          "sample": 3,
                          "small_sample_below": 30})
        # Every number but 1, from 2 to 52.
        self.assertEqual([row["number"] for row in body["companions"]],
                         list(range(2,
                                    53)))
        expected = 6 / 48 + 6 / 49 + 6 / 51
        self.assertEqual(self.row(body,
                                  2),
                         {"number": 2,
                          "count": 3,
                          "draws": 3,
                          "rate": 1.0,
                          "expected": round(expected,
                                            4),
                          "expected_rate": round(expected / 3,
                                                 4),
                          "ratio": round(3 / expected,
                                         4)})


    def test_numbers_in_any_order(self):

        body = self.get("?numbers=49, 2")
        self.assertEqual((body["numbers"], body["sample"]),
                         ([2,
                           49],
                          3))


    def test_bonus(self):

        # The bonus 7 joins the counted numbers, and chance counts 8 per draw.
        row = self.row(self.get("?numbers=1&include_bonus=true"),
                       7)
        self.assertEqual(row["count"],
                         3)
        self.assertEqual(row["expected"],
                         round(7 / 48 + 7 / 49 + 7 / 51,
                               4))


    def test_era_filter(self):

        body = self.get("?numbers=2&era=52")
        self.assertEqual((body["draws"], body["sample"], self.row(body,
                                                                  51)["count"]),
                         (2,
                          2,
                          1))


    def test_never_drawn_together(self):

        row = self.row(self.get("?numbers=1,10"),
                       2)
        self.assertEqual((row["draws"], row["rate"], row["expected_rate"], row["ratio"]),
                         (0,
                          None,
                          None,
                          None))


    def test_bad_parameters(self):

        for query in ("",
                      "?numbers=",
                      "?numbers=7,x",
                      "?numbers=1.5",
                      "?numbers=1,2,3,4,5,6,7",
                      "?numbers=0",
                      "?numbers=53",
                      "?numbers=7,7",
                      "?numbers=51&era=49",
                      "?numbers=7&era=51",
                      "?numbers=7&include_bonus=yes"):
            with self.subTest(query=query):
                self.assertEqual(self.client.get(COMPANIONS_URL + query).status_code,
                                 400)


    def test_few_queries(self):

        # draws + prefetched numbers, however many draws there are.
        with self.assertNumQueries(2):
            self.get("?numbers=7")


    def test_no_draws(self):

        LottoMaxDraw.objects.all().delete()
        body = self.get("?numbers=7")
        self.assertEqual((body["draws"], body["sample"], body["companions"]),
                         (0,
                          0,
                          []))
