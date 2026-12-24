# Python
from io import StringIO
from pathlib import Path
import tempfile

# Django
from django.core.management import (CommandError,
                                    call_command)
from django.test import TestCase

# App
from apps.draws.importers import (CsvFormatError,
                                  import_draws,
                                  read_lotto_max_csv)
from apps.draws.models import LottoMaxDraw


HEADER = "draw_date,day_of_week,n1,n2,n3,n4,n5,n6,n7,bonus,ball_pool,source\n"
# Two real draws from lotto_max_draws.csv (one per era).
ROWS = ("2009-09-25,Friday,5,17,19,25,31,38,46,4,49,wclc-inception\n"
        "2026-12-18,Friday,3,5,8,15,31,33,35,47,52,playnow\n")


class ImportTests(TestCase):

    def setUp(self):

        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)


    def write_csv(self,
                  text):

        path = Path(self.folder.name) / "lotto_max_draws.csv"
        path.write_text(text)

        return path


    def test_first_import_creates_draws(self):

        counts = import_draws(read_lotto_max_csv(self.write_csv(HEADER + ROWS)))
        self.assertEqual(counts,
                         {"created": 2,
                          "updated": 0,
                          "unchanged": 0})
        draw = LottoMaxDraw.objects.get(date="2026-12-18")
        self.assertEqual(draw.era,
                         52)
        self.assertEqual(draw.source,
                         "playnow")
        self.assertEqual([number.number for number in draw.numbers.all()],
                         [3,
                          5,
                          8,
                          15,
                          31,
                          33,
                          35,
                          47])
        self.assertEqual(draw.numbers.get(is_bonus=True).number,
                         47)


    def test_second_import_changes_nothing(self):

        path = self.write_csv(HEADER + ROWS)
        import_draws(read_lotto_max_csv(path))
        counts = import_draws(read_lotto_max_csv(path))
        self.assertEqual(counts,
                         {"created": 0,
                          "updated": 0,
                          "unchanged": 2})
        self.assertEqual(LottoMaxDraw.objects.count(),
                         2)


    def test_changed_row_is_updated(self):

        import_draws(read_lotto_max_csv(self.write_csv(HEADER + ROWS)))
        fixed = ROWS.replace(",47,52,playnow",
                             ",48,52,olg")
        counts = import_draws(read_lotto_max_csv(self.write_csv(HEADER + fixed)))
        self.assertEqual(counts["updated"],
                         1)
        draw = LottoMaxDraw.objects.get(date="2026-12-18")
        self.assertEqual(draw.source,
                         "olg")
        self.assertEqual(draw.numbers.get(is_bonus=True).number,
                         48)
        self.assertEqual(draw.numbers.count(),
                         8)


    def test_unexpected_columns_rejected(self):

        path = self.write_csv(HEADER.replace("bonus",
                                             "extra") + ROWS)
        with self.assertRaises(CsvFormatError):
            read_lotto_max_csv(path)


    def test_ball_pool_disagreeing_with_eras_rejected(self):

        path = self.write_csv(HEADER + ROWS.replace(",4,49,",
                                                    ",4,50,"))
        with self.assertRaises(CsvFormatError):
            read_lotto_max_csv(path)


    def test_command_with_path(self):

        self.write_csv(HEADER + ROWS)
        out = StringIO()
        call_command("import_kaggle",
                     path=self.folder.name,
                     stdout=out)
        self.assertIn("2 created",
                      out.getvalue())


    def test_command_missing_file(self):

        with self.assertRaises(CommandError):
            call_command("import_kaggle",
                         path=self.folder.name,
                         stdout=StringIO())
