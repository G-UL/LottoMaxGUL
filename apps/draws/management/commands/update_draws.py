"""Update the Lotto Max draws: download the newest dataset, import, validate, tidy up.

The one command to run by hand or from the scheduled update (scripts/update_draws.sh).
"""
# Django
from django.core.management import call_command
from django.core.management.base import BaseCommand

# App
from apps.draws.dataset import (KEEP_VERSIONS,
                                dataset_folder,
                                prune_versions)


class Command(BaseCommand):

    help = ("Download the newest Lottizen dataset (if there is one), import it, validate the "
            "draws, then delete old downloaded versions.")


    def add_arguments(self,
                      parser):

        parser.add_argument("--path",
                            help="Use an already-downloaded dataset folder (no download, nothing deleted).")
        parser.add_argument("--keep",
                            default=KEEP_VERSIONS,
                            help=f"Downloaded versions to keep (default {KEEP_VERSIONS}).",
                            type=int)


    def handle(self,
               *args,
               **options):

        # One download (or cache check) for both steps, so they read the same version.
        folder = dataset_folder(options["path"],
                                self.stdout)
        call_command("import_kaggle",
                     path=str(folder),
                     stdout=self.stdout)
        # Raises CommandError when a check fails: the command then fails and deletes nothing.
        call_command("validate_draws",
                     path=str(folder),
                     stdout=self.stdout)
        if (not options["path"]):
            removed = prune_versions(folder,
                                     options["keep"])
            if (removed):
                self.stdout.write(f"Deleted old dataset versions: {', '.join(str(number) for number in removed)}")

        self.stdout.write(self.style.SUCCESS("Update finished."))
