# Python
from io import StringIO
from pathlib import Path
from unittest import mock
import tempfile

# Django
from django.core.management import (CommandError,
                                    call_command)
from django.test import (SimpleTestCase,
                         TestCase)

# App
from apps.draws.dataset import prune_versions
from apps.draws.models import LottoMaxDraw


HEADER = "draw_date,day_of_week,n1,n2,n3,n4,n5,n6,n7,bonus,ball_pool,source\n"
MISSING_HEADER = "game,draw_date,status,reason\n"
# One 1-52 draw with 52 in it: no gaps, and the era's highest number is 52.
VALID_ROW = "2026-12-15,Tuesday,1,2,3,4,5,6,52,7,52,playnow\n"
# A real 1-49 draw whose highest number is 46: validate_draws expects 49 in that era.
INVALID_ROW = "2009-09-25,Friday,5,17,19,25,31,38,46,4,49,wclc-inception\n"


def make_versions(root,
                  numbers):
    """Create root/versions/<number>/ folders, like kagglehub's cache; return root/versions."""

    versions = Path(root) / "versions"
    for number in numbers:
        (versions / str(number)).mkdir(parents=True)

    return versions


def write_dataset(folder,
                  row):
    """Write the two files update_draws reads: one Lotto Max row and an empty missing list."""

    (folder / "lotto_max_draws.csv").write_text(HEADER + row)
    (folder / "missing_draws.csv").write_text(MISSING_HEADER)


class PruneVersionsTests(SimpleTestCase):

    def setUp(self):

        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)


    def remaining(self,
                  versions):

        return sorted(int(child.name) for child in versions.iterdir())


    def test_keeps_the_newest(self):

        versions = make_versions(self.root.name,
                                 [11,
                                  12,
                                  13,
                                  14])
        self.assertEqual(prune_versions(versions / "14",
                                        keep=2),
                         [11,
                          12])
        self.assertEqual(self.remaining(versions),
                         [13,
                          14])


    def test_never_deletes_the_folder_in_use(self):

        versions = make_versions(self.root.name,
                                 [11,
                                  12,
                                  13,
                                  14])
        prune_versions(versions / "11",
                       keep=1)
        self.assertEqual(self.remaining(versions),
                         [11,
                          14])


    def test_numbers_sort_as_numbers(self):

        # 9 is older than 10, although "9" sorts after "10" as text.
        versions = make_versions(self.root.name,
                                 [9,
                                  10,
                                  11])
        prune_versions(versions / "11",
                       keep=2)
        self.assertEqual(self.remaining(versions),
                         [10,
                          11])


    def test_leaves_other_folders_alone(self):

        versions = make_versions(self.root.name,
                                 [13,
                                  14])
        (versions / "notes").mkdir()
        self.assertEqual(prune_versions(versions / "14",
                                        keep=1),
                         [13])
        self.assertTrue((versions / "notes").exists())


    def test_only_inside_a_versions_folder(self):

        other = make_versions(self.root.name,
                              [1,
                               2,
                               3]).parent
        (other / "data").mkdir()
        self.assertEqual(prune_versions(other / "data",
                                        keep=1),
                         [])


class UpdateDrawsTests(TestCase):

    def setUp(self):

        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        self.versions = make_versions(self.root.name,
                                      [12,
                                       13,
                                       14])
        self.newest = self.versions / "14"


    def update(self,
               **options):
        """Run update_draws with kagglehub's download replaced by the fake newest folder."""

        out = StringIO()
        with mock.patch("apps.draws.dataset.kagglehub.dataset_download",
                        return_value=str(self.newest)) as download:
            call_command("update_draws",
                         stdout=out,
                         **options)

        self.download = download

        return out.getvalue()


    def test_imports_validates_and_tidies_up(self):

        write_dataset(self.newest,
                      VALID_ROW)
        out = self.update()
        self.assertEqual(self.download.call_count,
                         1)
        self.assertEqual(LottoMaxDraw.objects.count(),
                         1)
        self.assertIn("All checks passed.",
                      out)
        self.assertIn("Deleted old dataset versions: 12",
                      out)
        self.assertEqual(sorted(child.name for child in self.versions.iterdir()),
                         ["13",
                          "14"])


    def test_running_again_changes_nothing(self):

        write_dataset(self.newest,
                      VALID_ROW)
        self.update()
        out = self.update()
        self.assertIn("0 created, 0 updated, 1 unchanged",
                      out)
        self.assertIn("Update finished.",
                      out)


    def test_failed_validation_fails_and_keeps_every_version(self):

        write_dataset(self.newest,
                      INVALID_ROW)
        with self.assertRaises(CommandError):
            self.update()

        self.assertEqual(sorted(child.name for child in self.versions.iterdir()),
                         ["12",
                          "13",
                          "14"])


    def test_path_neither_downloads_nor_deletes(self):

        write_dataset(self.newest,
                      VALID_ROW)
        out = self.update(path=str(self.newest))
        self.assertEqual(self.download.call_count,
                         0)
        self.assertIn("Update finished.",
                      out)
        self.assertEqual(len(list(self.versions.iterdir())),
                         3)
