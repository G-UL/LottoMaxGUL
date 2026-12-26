# Django
from django.test import TestCase

# App
from apps.draws.tests.factories import (BONUS,
                                        MAIN,
                                        make_draw)


URL = "/api/lotto-max/draws/"
LATEST_URL = "/api/lotto-max/draws/latest/"
# 17 more draw days in the 1-52 era, to go past one page (20 items).
MORE_DAYS = ["2026-04-17",
             "2026-04-21",
             "2026-04-24",
             "2026-04-28",
             "2026-05-01",
             "2026-05-05",
             "2026-05-08",
             "2026-05-12",
             "2026-05-15",
             "2026-05-19",
             "2026-05-22",
             "2026-05-26",
             "2026-05-29",
             "2026-06-02",
             "2026-06-05",
             "2026-06-09",
             "2026-06-12"]
BAD_QUERIES = ["?era=51",
               "?era=abc",
               "?from=2019-13-01",
               "?to=yesterday",
               "?from=2019-05-17&to=2019-05-14"]


class DrawListTests(TestCase):

    def setUp(self):

        # One draw per era, plus a second 1-50 draw.
        make_draw("2009-09-25")
        make_draw("2019-05-14")
        make_draw("2019-05-17")
        make_draw("2026-04-14")


    def get_dates(self,
                  query=""):
        """GET the list and return the dates in the order they came back."""

        response = self.client.get(URL + query)
        self.assertEqual(response.status_code,
                         200,
                         response.content)

        return [draw["date"] for draw in response.json()["results"]]


    def test_newest_first(self):

        self.assertEqual(self.get_dates(),
                         ["2026-04-14",
                          "2019-05-17",
                          "2019-05-14",
                          "2009-09-25"])


    def test_draw_shape(self):

        draw = self.client.get(URL).json()["results"][0]
        self.assertEqual(draw,
                         {"date": "2026-04-14",
                          "era": 52,
                          "numbers": MAIN,
                          "bonus": BONUS,
                          "source": ""})


    def test_paginated(self):

        for day in MORE_DAYS:
            make_draw(day)

        body = self.client.get(URL).json()
        self.assertEqual(body["count"],
                         21)
        self.assertEqual(len(body["results"]),
                         20)
        self.assertIsNotNone(body["next"])
        self.assertEqual(len(self.client.get(URL + "?page=2").json()["results"]),
                         1)


    def test_few_queries(self):

        # count + draws + prefetched numbers, however many draws there are.
        with self.assertNumQueries(3):
            self.client.get(URL)


    def test_era_filter(self):

        self.assertEqual(self.get_dates("?era=50"),
                         ["2019-05-17",
                          "2019-05-14"])


    def test_date_range_filter(self):

        self.assertEqual(self.get_dates("?from=2019-05-14&to=2019-05-17"),
                         ["2019-05-17",
                          "2019-05-14"])
        self.assertEqual(self.get_dates("?from=2019-05-15"),
                         ["2026-04-14",
                          "2019-05-17"])
        self.assertEqual(self.get_dates("?to=2019-05-13"),
                         ["2009-09-25"])


    def test_bad_parameters(self):

        for query in BAD_QUERIES:
            with self.subTest(query=query):
                self.assertEqual(self.client.get(URL + query).status_code,
                                 400)


class LatestDrawTests(TestCase):

    def test_newest_draw(self):

        make_draw("2019-05-14")
        make_draw("2026-04-14")
        response = self.client.get(LATEST_URL)
        self.assertEqual(response.status_code,
                         200)
        self.assertEqual(response.json(),
                         {"date": "2026-04-14",
                          "era": 52,
                          "numbers": MAIN,
                          "bonus": BONUS,
                          "source": ""})


    def test_few_queries(self):

        make_draw("2026-04-14")
        # draw + prefetched numbers
        with self.assertNumQueries(2):
            self.client.get(LATEST_URL)


    def test_no_draws(self):

        self.assertEqual(self.client.get(LATEST_URL).status_code,
                         404)
