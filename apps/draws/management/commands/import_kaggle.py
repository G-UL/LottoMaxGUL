"""Download the Lottizen Kaggle dataset and import Lotto Max draws (safe to run repeatedly)."""
# Django
from django.core.management.base import (BaseCommand,
                                         CommandError)

# App
from apps.draws.dataset import (LOTTO_MAX_FILE,
                                dataset_folder)
from apps.draws.importers import (CsvFormatError,
                                  import_draws,
                                  read_lotto_max_csv)
from apps.draws.models import LottoMaxDraw


class Command(BaseCommand):

    help = "Download the Lottizen Kaggle dataset and import lotto_max_draws.csv."


    def add_arguments(self,
                      parser):

        parser.add_argument("--path",
                            help="Use an already-downloaded dataset folder instead of downloading.")


    def handle(self,
               *args,
               **options):

        folder = dataset_folder(options["path"],
                                self.stdout)
        csv_path = folder / LOTTO_MAX_FILE
        if (not csv_path.exists()):

            raise CommandError(f"{csv_path} not found")

        try:
            rows = read_lotto_max_csv(csv_path)
        except CsvFormatError as error:

            raise CommandError(str(error)) from error

        counts = import_draws(rows)
        self.stdout.write(self.style.SUCCESS(f"Imported {len(rows)} draws from {csv_path}: "
                                             f"{counts['created']} created, "
                                             f"{counts['updated']} updated, "
                                             f"{counts['unchanged']} unchanged."))
        not_in_csv = LottoMaxDraw.objects.exclude(date__in=[row["date"] for row in rows])
        if (not_in_csv.exists()):
            self.stdout.write(self.style.WARNING(f"{not_in_csv.count()} draws in the database "
                                                 "are not in the CSV (left as they are)."))
