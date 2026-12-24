"""Check the imported Lotto Max draws against the rules in docs/DATA.md."""
# Django
from django.core.management.base import (BaseCommand,
                                         CommandError)

# App
from apps.draws.dataset import (MISSING_FILE,
                                dataset_folder)
from apps.draws.models import LottoMaxDraw
from apps.draws.validation import (era_summary,
                                   read_missing_dates,
                                   validate)


class Command(BaseCommand):

    help = "Validate the imported Lotto Max draws (numbers, eras, draw days, missing draws)."


    def add_arguments(self,
                      parser):

        parser.add_argument("--path",
                            help="Use an already-downloaded dataset folder instead of downloading.")


    def handle(self,
               *args,
               **options):

        draws = list(LottoMaxDraw.objects.prefetch_related("numbers").order_by("date"))
        if (not draws):

            raise CommandError("No draws in the database. Run import_kaggle first.")

        folder = dataset_folder(options["path"],
                                self.stdout)
        missing_dates = read_missing_dates(folder / MISSING_FILE)
        for era, info in era_summary(draws).items():
            self.stdout.write(f"era {era}: {info['draws']} draws, highest number {info['max']}")

        self.stdout.write(f"Total: {len(draws)} draws, "
                          f"{len(missing_dates)} Lotto Max entries in {MISSING_FILE}")
        problems = validate(draws,
                            missing_dates)
        for problem in problems:
            self.stdout.write(self.style.ERROR(problem))

        if (problems):

            raise CommandError(f"{len(problems)} problems found.")

        self.stdout.write(self.style.SUCCESS("All checks passed."))
