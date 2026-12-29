# Django
from django.contrib.auth.models import User
from django.test import (Client,
                         TestCase)

# App
from apps.draws.models import LottoMaxDraw
from apps.draws.tests.factories import make_draw


URL = "/api/lotto-max/check/"
JSON = "application/json"
# The line sent in most tests, unsorted on purpose.
PICKED = [7,
          6,
          5,
          4,
          3,
          2,
          1]
# Bad "numbers" values and the start of the message each one gets.
BAD_NUMBERS = [("1,2,3,4,5,6,7",
                "Send a list"),
               ([1,
                 2,
                 3],
                "Send exactly 7 numbers, not 3."),
               ([1,
                 2,
                 3,
                 4,
                 5,
                 6,
                 7,
                 8],
                "Send exactly 7 numbers, not 8."),
               ([1,
                 2,
                 3,
                 4,
                 5,
                 6,
                 "7"],
                "Every number must be a whole number."),
               ([1,
                 2,
                 3,
                 4,
                 5,
                 6,
                 7.5],
                "Every number must be a whole number."),
               ([1,
                 2,
                 3,
                 4,
                 5,
                 6,
                 True],
                "Every number must be a whole number."),
               ([0,
                 2,
                 3,
                 4,
                 5,
                 6,
                 7],
                "Every number must be from 1 to 52."),
               ([1,
                 2,
                 3,
                 4,
                 5,
                 6,
                 53],
                "Every number must be from 1 to 52."),
               ([1,
                 1,
                 2,
                 3,
                 4,
                 5,
                 6],
                "The numbers must all be different.")]


class CheckApiTests(TestCase):

    def setUp(self):

        # 7 matches, then 3 matches plus the bonus, then 1 match (no bonus number).
        make_draw("2019-05-14",
                  main=[1,
                        2,
                        3,
                        4,
                        5,
                        6,
                        7],
                  bonus=8)
        make_draw("2019-05-17",
                  main=[1,
                        2,
                        3,
                        10,
                        11,
                        12,
                        13],
                  bonus=4)
        make_draw("2026-04-14",
                  main=[1,
                        20,
                        21,
                        22,
                        23,
                        24,
                        25],
                  bonus=None)


    def post(self,
             body,
             client=None):
        """POST body as JSON and return the response."""

        return (client or self.client).post(URL,
                                            body,
                                            content_type=JSON)


    def test_summary(self):

        response = self.post({"numbers": PICKED})
        self.assertEqual(response.status_code,
                         200,
                         response.content)
        data = response.json()
        self.assertEqual(data["numbers"],
                         sorted(PICKED))
        self.assertEqual(data["draws"],
                         3)
        rows = {row["matches"]: row for row in data["summary"]}
        self.assertEqual(list(rows),
                         [7,
                          6,
                          5,
                          4,
                          3,
                          2,
                          1,
                          0])
        self.assertEqual({matches: row["draws"] for matches, row in rows.items() if (row["draws"])},
                         {7: 1,
                          3: 1,
                          1: 1})
        self.assertEqual(rows[3]["with_bonus"],
                         1)
        self.assertAlmostEqual(sum(row["expected"] for row in rows.values()),
                               3,
                               places=3)


    def test_results_newest_first(self):

        results = self.post({"numbers": PICKED}).json()["results"]
        self.assertEqual([result["date"] for result in results],
                         ["2019-05-17",
                          "2019-05-14"])
        self.assertEqual(results[0],
                         {"date": "2019-05-17",
                          "era": 50,
                          "numbers": [1,
                                      2,
                                      3,
                                      10,
                                      11,
                                      12,
                                      13],
                          "bonus": 4,
                          "source": "",
                          "matched": [1,
                                      2,
                                      3],
                          "bonus_matched": True})


    def test_logged_in_browser_needs_no_csrf_token(self):
        """The API has no session login, so DRF does not ask for a CSRF token."""

        client = Client(enforce_csrf_checks=True)
        client.force_login(User.objects.create_user("admin"))
        response = self.post({"numbers": PICKED},
                             client=client)
        self.assertEqual(response.status_code,
                         200,
                         response.content)


    def test_bad_numbers(self):

        for numbers, message in BAD_NUMBERS:
            with self.subTest(numbers=numbers):
                response = self.post({"numbers": numbers})
                self.assertEqual(response.status_code,
                                 400)
                self.assertTrue(response.json()["numbers"].startswith(message),
                                response.json())


    def test_bad_bodies(self):

        for body in ({},
                     [1,
                      2]):
            with self.subTest(body=body):
                response = self.post(body)
                self.assertEqual(response.status_code,
                                 400)
                self.assertIn("numbers",
                              response.json())

        self.assertEqual(self.post("not json").status_code,
                         400)


    def test_get_not_allowed(self):

        self.assertEqual(self.client.get(URL).status_code,
                         405)


    def test_few_queries(self):

        # draws + prefetched numbers, however many draws there are.
        with self.assertNumQueries(2):
            self.post({"numbers": PICKED})


    def test_no_draws(self):

        LottoMaxDraw.objects.all().delete()
        data = self.post({"numbers": PICKED}).json()
        self.assertEqual(data["draws"],
                         0)
        self.assertEqual(data["results"],
                         [])
        self.assertEqual({(row["draws"], row["expected"]) for row in data["summary"]},
                         {(0,
                           0)})
