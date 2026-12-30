"""The Lottizen Kaggle dataset: its name, its files and how to get its folder."""
# Python
from pathlib import Path
import shutil

# Package
import kagglehub


DATASET = "lottizen/canada-lottery-draw-history"
LOTTO_MAX_FILE = "lotto_max_draws.csv"
MISSING_FILE = "missing_draws.csv"
# update_draws keeps this many downloaded versions (kagglehub keeps every one, ~10 MB each).
KEEP_VERSIONS = 2


def dataset_folder(path,
                   stdout):
    """Return the dataset folder: path when given, otherwise download it (or reuse the cache)."""

    if (path):

        return Path(path)

    stdout.write(f"Downloading {DATASET} ...")
    folder = Path(kagglehub.dataset_download(DATASET))
    stdout.write(f"Using {folder}")

    return folder


def prune_versions(folder,
                   keep=KEEP_VERSIONS):
    """Delete old downloaded versions next to folder, keeping the newest keep and folder.

    kagglehub stores each version in .../versions/<number>/. Only folders named by a number
    inside a "versions" folder are touched. Returns the deleted version numbers, oldest first.
    """

    versions = Path(folder).parent
    if (versions.name != "versions"):

        return []

    numbers = sorted(int(child.name)
                     for child in versions.iterdir()
                     if (child.is_dir() and
                         child.name.isdigit()))
    # numbers[-0:] would be every number, so keep=0 needs its own case.
    kept = set(numbers[-keep:] if (0 < keep) else [])
    if (Path(folder).name.isdigit()):
        kept.add(int(Path(folder).name))

    removed = [number for number in numbers if (number not in kept)]
    for number in removed:
        shutil.rmtree(versions / str(number))

    return removed
