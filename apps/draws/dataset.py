"""The Lottizen Kaggle dataset: its name, its files and how to get its folder."""
# Python
from pathlib import Path

# Package
import kagglehub


DATASET = "lottizen/canada-lottery-draw-history"
LOTTO_MAX_FILE = "lotto_max_draws.csv"
MISSING_FILE = "missing_draws.csv"


def dataset_folder(path,
                   stdout):
    """Return the dataset folder: path when given, otherwise download it (or reuse the cache)."""

    if (path):

        return Path(path)

    stdout.write(f"Downloading {DATASET} ...")
    folder = Path(kagglehub.dataset_download(DATASET))
    stdout.write(f"Using {folder}")

    return folder
