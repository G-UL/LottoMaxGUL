# Python
from datetime import date
from io import StringIO
from pathlib import Path
import tempfile

# Django
from django.core.management import (CommandError,
                                    call_command)
from django.test import (SimpleTestCase,
                         TestCase)

# App
from apps.draws.models import (LottoMaxDraw,
                               LottoMaxNumber)
from apps.draws.validation import (check_draw,
                                   check_era_maximums,
                                   is_draw_day,
                                   read_missing_dates,
                                   unexplained_gaps)


# A valid main draw for any era (7 distinct numbers within 1-49).
MAIN = [1,
        2,
        3,
        4,
        5,
        6,
        49]
BONUS = 7
MISSING_HEADER = "game,draw_date,status,reason\n"


def make_draw(day,
              main=MAIN,
              bonus=BONUS):
    """Create a draw on day (YYYY-MM-DD) and return it with its numbers prefetched."""

    draw = LottoMaxDraw.objects.create(date=date.fromisoformat(day))
    for position, number in enumerate(main,
                                      start=1):
        LottoMaxNumber.objects.create(draw=draw,
                                      number=number,
                                      position=position)

    if (bonus is not None):
        LottoMaxNumber.objects.create(draw=draw,
                                      is_bonus=True,
                                      number=bonus)

    return LottoMaxDraw.objects.prefetch_related("numbers").get(pk=draw.pk)


def dates(*days):
    """Turn YYYY-MM-DD strings into a list of dates."""

    return [date.fromisoformat(day) for day in days]


class IsDrawDayTests(SimpleTestCase):

    def test_draw_days(self):

        cases = [
            ("2009-09-25",
             True),    # Friday
            ("2019-05-07",
             False),   # Tuesday before Tuesday draws started
            ("2019-05-14",
             True),    # first Tuesday draw
            ("2019-05-15",
             False),   # Wednesday
        ]
        for day, expected in cases:
            with self.subTest(day=day):
                self.assertEqual(is_draw_day(date.fromisoformat(day)),
                                 expected)


class CheckDrawTests(TestCase):

    def assert_one_problem(self,
                           draw,
                           text):

        problems = check_draw(draw)
        self.assertEqual(len(problems),
                         1,
                         problems)
        self.assertIn(text,
                      problems[0])


    def test_valid_draw(self):

        self.assertEqual(check_draw(make_draw("2009-09-25")),
                         [])


    def test_six_main_numbers(self):

        self.assert_one_problem(make_draw("2009-09-25",
                                          main=MAIN[:6]),
                                "6 main numbers")


    def test_no_bonus(self):

        self.assert_one_problem(make_draw("2009-09-25",
                                          bonus=None),
                                "0 bonus numbers")


    def test_number_outside_era(self):

        # 51 is allowed by the database (1-52) but not in the 1-50 era.
        self.assert_one_problem(make_draw("2019-05-14",
                                          bonus=51),
                                "outside 1-50")


    def test_not_a_draw_day(self):

        self.assert_one_problem(make_draw("2019-05-15"),
                                "is not a draw day")


    def test_era_disagrees_with_date(self):

        draw = make_draw("2019-05-14")
        LottoMaxDraw.objects.filter(pk=draw.pk).update(era=52)
        draw.refresh_from_db()
        self.assert_one_problem(draw,
                                "eras.py says 50")


class EraMaximumTests(SimpleTestCase):

    def test_highest_number_must_reach_the_era(self):

        self.assertEqual(check_era_maximums({49: {"draws": 1,
                                                  "max": 49}}),
                         [])
        self.assertEqual(len(check_era_maximums({49: {"draws": 1,
                                                      "max": 48}})),
                         1)


class GapTests(SimpleTestCase):

    def test_missing_friday_is_reported(self):

        self.assertEqual(unexplained_gaps(dates("2009-09-25",
                                                "2009-10-09"),
                                          set()),
                         ["2009-10-02: no draw, and not explained in missing_draws.csv"])


    def test_missing_friday_explained(self):

        self.assertEqual(unexplained_gaps(dates("2009-09-25",
                                                "2009-10-09"),
                                          set(dates("2009-10-02"))),
                         [])


    def test_missing_friday_between_tuesdays(self):

        self.assertEqual(len(unexplained_gaps(dates("2019-05-14",
                                                    "2019-05-21"),
                                              set())),
                         1)


class MissingDatesTests(SimpleTestCase):

    def setUp(self):

        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)


    def write(self,
              text):

        path = Path(self.folder.name) / "missing_draws.csv"
        path.write_text(text)

        return path


    def test_only_lotto_max_rows(self):

        path = self.write(MISSING_HEADER +
                          "bc-49,2003-07-23,no_result_on_record,x\n"
                          "lotto-max,2025-01-02,left_out,typo\n")
        self.assertEqual(read_missing_dates(path),
                         set(dates("2025-01-02")))


    def test_unexpected_columns_rejected(self):

        with self.assertRaises(ValueError):
            read_missing_dates(self.write("game,date\n"))


class ValidateDrawsCommandTests(TestCase):

    def setUp(self):

        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        (Path(self.folder.name) / "missing_draws.csv").write_text(MISSING_HEADER)


    def run_command(self):

        out = StringIO()
        call_command("validate_draws",
                     path=self.folder.name,
                     stdout=out)

        return out.getvalue()


    def test_all_checks_pass(self):

        make_draw("2009-09-25")
        self.assertIn("All checks passed.",
                      self.run_command())


    def test_problem_fails_the_command(self):

        make_draw("2009-09-25")
        make_draw("2009-10-09")   # 2009-10-02 is missing
        with self.assertRaises(CommandError):
            self.run_command()


    def test_empty_database(self):

        with self.assertRaises(CommandError):
            self.run_command()
