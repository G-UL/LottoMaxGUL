# Data guide

Where the draw data comes from, how to download it, and what is in the files.

## Source and license

- Dataset: [`lottizen/canada-lottery-draw-history`](https://www.kaggle.com/datasets/lottizen/canada-lottery-draw-history) on Kaggle
- Maintained by [Lottizen](https://lottizen.com), compiled from the lottery operators' own
  published results (OLG, BCLC/PlayNow, WCLC, Loto-Québec, Atlantic Lottery)
- License: **CC BY 4.0**. Credit "Lottizen (lottizen.com)" with a link, and the lottery
  agencies as the original publishers. This is the footer text required in `CLAUDE.md`.
- Updated **weekly**. Each update is a new Kaggle dataset version.
- We never scrape OLG, BCLC or PlayNow sites; this dataset is our only source.

## Download

### 1. Kaggle token (once)

1. Sign in at kaggle.com → **Settings → API** → create an API token.
2. Put it in `.env` (never commit it):
   ```
   KAGGLE_API_TOKEN=<your token>
   ```
   `kagglehub` (1.0+) reads this variable through `kagglesdk`.

### 2. Download

```bash
docker compose run --rm web python -c \
  "import kagglehub; print(kagglehub.dataset_download('lottizen/canada-lottery-draw-history'))"
```

`import_kaggle` (below) does this for you; the command above is for exploring by hand.

- Files are saved under `data/raw/kagglehub/` (set by `KAGGLEHUB_CACHE` in the `Dockerfile`).
  This folder is on the host and gitignored, so it survives container rebuilds.
- Each dataset version gets its own folder, e.g.
  `data/raw/kagglehub/datasets/lottizen/canada-lottery-draw-history/versions/13/`.
  `dataset_download()` returns the path of the latest version: always use the returned path,
  never a hard-coded version number.
- Already-downloaded versions are reused from the cache.

## Commands

Run `migrate` once first, so the tables exist.

### `import_kaggle`: download and import

```bash
docker compose run --rm web python manage.py import_kaggle
```

1. Downloads the latest dataset version with `kagglehub` (needs `KAGGLE_API_TOKEN`), or
   reuses it from the cache.
2. Reads `lotto_max_draws.csv`. It stops with an error, importing nothing, when:
   - the header is not exactly the expected columns (we never guess columns), or
   - a row's `ball_pool` disagrees with `apps/draws/eras.py`.
3. Imports all draws in one transaction, using `draw_date` as the unique key:
   - **created**: a new date
   - **updated**: the numbers or `source` changed (the 8 numbers are replaced)
   - **unchanged**: identical, so nothing is written

It is **safe to run repeatedly**: a second run reports `0 created, 0 updated, 1297 unchanged`.
Draws in the database that are no longer in the CSV are kept, with a warning.

Example output:

```
Downloading lottizen/canada-lottery-draw-history ...
Using /app/data/raw/kagglehub/datasets/lottizen/canada-lottery-draw-history/versions/13
Imported 1297 draws from .../versions/13/lotto_max_draws.csv: 1297 created, 0 updated, 0 unchanged.
```

Options:

| Option | Meaning |
|---|---|
| `--path DIR` | Use an already-downloaded dataset folder (no download, no token needed) |

```bash
docker compose run --rm web python manage.py import_kaggle \
  --path data/raw/kagglehub/datasets/lottizen/canada-lottery-draw-history/versions/13
```

To update an existing database later, `update_draws` (below) does the download, the import,
the validation and the cleanup in one step.

### `validate_draws`: check the imported data

Run it after every import:

```bash
docker compose run --rm web python manage.py validate_draws
```

It reads the draws from the database and `missing_draws.csv` from the dataset folder
(downloaded or cached like `import_kaggle`; `--path DIR` works the same way). Checks:

| Check | Problem reported when |
|---|---|
| Main numbers | a draw does not have exactly 7, or has duplicates |
| Bonus | a draw does not have exactly 1, or it is also a main number |
| Era | the stored era disagrees with `apps/draws/eras.py` |
| Number range | a number is outside 1–era (e.g. 51 in the 1–50 era) |
| Draw day | a draw is not on a Friday, or a Tuesday from 2019-05-14 |
| Highest number per era | the highest number seen in an era is not 49, 50 or 52 |
| Gaps | a draw day between the first and last draw has no draw and is not in `missing_draws.csv` |

Example output:

```
era 49: 503 draws, highest number 49
era 50: 722 draws, highest number 50
era 52: 72 draws, highest number 52
Total: 1297 draws, 2 Lotto Max entries in missing_draws.csv
All checks passed.
```

When something is wrong, each problem is printed on its own line and the command fails
(exit code 1), so a cron job or script can notice.

### `update_draws`: update in one step

```bash
docker compose run --rm web python manage.py update_draws
```

1. Asks Kaggle for the newest dataset version and downloads it if it is new (otherwise it
   uses the cache).
2. Runs `import_kaggle` and then `validate_draws` on that one folder.
3. Only if both succeed, deletes old downloaded versions, keeping the newest 2 (each is
   about 10 MB). A failed run keeps everything, so the failing version can be inspected.

| Option | Meaning |
|---|---|
| `--path DIR` | Use an already-downloaded dataset folder (no download, nothing deleted) |
| `--keep N` | How many downloaded versions to keep (default 2) |

It fails (exit code 1) when the import or a validation check fails.

## Scheduled update

Lottizen publishes a new dataset version **once a week**, on a day between Wednesday and
Saturday at about 09:40 Toronto time (versions 9 to 14, 2026-11-18 to 2026-12-26). A run
every **Sunday** therefore always picks up that week's update.

### The script

`scripts/update_draws.sh` runs `update_draws` in the `web` container and adds what a
scheduled job needs:

- writes timestamped lines and the command's output to `logs/update.log` (gitignored)
- a lock (`logs/update.lock`), so two runs never overlap
- finds `docker` even with cron's almost empty `PATH`
- exits with the command's exit code

```bash
scripts/update_draws.sh               # update now, on any machine
scripts/update_draws.sh --scheduled   # what cron runs: only where .env has SCHEDULED_UPDATE=on
```

The `--scheduled` switch keeps the job off everywhere except the server. On a machine
without `SCHEDULED_UPDATE=on` in `.env` (a development machine), it only logs
`Scheduled update is off on this machine` and changes nothing. Running the script by hand,
without `--scheduled`, always updates.

### Install on the server (cron)

1. In the server's `.env`, add `SCHEDULED_UPDATE=on`.
2. Run `crontab -e` as the user that runs Docker and add (with the real project path):

   ```
   # Lotto Max update, Sundays 16:00 UTC (11:00 in Toronto in winter, 12:00 in summer)
   0 16 * * 0  /path/to/lottomaxgul/scripts/update_draws.sh --scheduled > /dev/null 2>&1
   ```

   The script writes its own log, so cron's output is discarded. The time is in the
   server's time zone (usually UTC). Some cron versions (e.g. cronie) support
   `CRON_TZ=America/Toronto` on the line above, then `0 11 * * 0` means 11:00 Toronto;
   Debian and Ubuntu's cron ignore `CRON_TZ`.
3. Test it once by hand: `scripts/update_draws.sh --scheduled`, then read the log.

### Check it

```bash
tail -n 20 logs/update.log
```

A good run:

```
2026-12-30 00:36:58 EST Update started.
...
Imported 1299 draws from .../versions/14/lotto_max_draws.csv: 2 created, 0 updated, 1297 unchanged.
...
All checks passed.
Update finished.
2026-12-30 00:37:00 EST Done.
```

A failed run ends with `Update FAILED (exit code 1). See the lines above.` If a run was
killed and `logs/update.lock` was left behind, the next run says `Another update is still
running`; when no update is running, delete that folder.

## Files

The dataset has one CSV per game (49 files, ~10 MB in total), plus a `README.md` and
`missing_draws.csv`. We use:

| File | Used for |
|---|---|
| `lotto_max_draws.csv` | All Lotto Max draws (imported) |
| `missing_draws.csv` | Validation: draws that are missing or left out, with reasons |
| `README.md` | The dataset's own documentation |

Other games for later (see the abstract models in `docs/SPEC.md`), e.g.
`daily_grand_draws.csv` (5 of 1–49 plus a Grand Number from a **separate** pool 1–7) and
`lotto_6_49_draws.csv` (6 of 1–49 plus a bonus).

### `lotto_max_draws.csv`

One row per draw, oldest first.

```
draw_date,day_of_week,n1,n2,n3,n4,n5,n6,n7,bonus,ball_pool,source
2009-09-25,Friday,5,17,19,25,31,38,46,4,49,wclc-inception
2026-12-18,Friday,3,5,8,15,31,33,35,47,52,playnow
```

| Column | Meaning |
|---|---|
| `draw_date` | Draw date, `YYYY-MM-DD`, local time of the draw. Unique. |
| `day_of_week` | Weekday name (`Tuesday` / `Friday`) |
| `n1`–`n7` | The 7 winning numbers, **already sorted ascending** |
| `bonus` | Bonus number (same pool as the main numbers) |
| `ball_pool` | Highest number in play: 49, 50 or 52 (our `era`) |
| `source` | Which official source the row was read from (see below) |

There is **no jackpot column** and no MaxMillions (main draw only).

`source` values: `wclc-inception` (WCLC "since inception" PDFs), `wclc`, `olg`,
`olg-feed`, `playnow`, `lotoquebec`, `lq`.

### `missing_draws.csv`

Covers all games. Filter on `game == "lotto-max"`.

```
game,draw_date,status,reason
```

| `status` | Meaning |
|---|---|
| `left_out` | Official sources disagree and no third source settles it, so the draw is not in the game file |
| `no_result_on_record` | A scheduled draw day with no published result (may be a day without a draw) |

## What we verified (version 13, downloaded 2026-12-23)

Checked with a one-off script against the CSV, as `CLAUDE.md` requires:

| Era (`ball_pool`) | Draws | First – last | Numbers seen | Days |
|---|---|---|---|---|
| 49 | 503 | 2009-09-25 – 2019-05-10 | 1–49 | Friday only |
| 50 | 722 | 2019-05-14 – 2026-04-10 | 1–50 | Tue 361, Fri 361 |
| 52 | 72 | 2026-04-14 – 2026-12-18 | 1–52 | Tue 36, Fri 36 |

- **Total: 1,297 draws.** The era boundaries in `CLAUDE.md` match the data.
- Every draw has 7 distinct numbers, already sorted; the bonus is never a main number.
- `draw_date` is unique and `day_of_week` always matches the date.
- No scheduled Tuesday/Friday (Friday only before 2019-05-14) is missing.
- `missing_draws.csv` has 2 Lotto Max rows, both `left_out` because of typos in the
  WCLC PDFs (2020-12-31 and 2025-01-02); neither date is a scheduled draw day, so they
  are not gaps.
- The dataset's own `README.md` can lag the CSV by a few draws (it said 1,294 draws to
  2026-12-08). Trust the CSV.

`validate_draws` (see Commands) repeats these checks after every import.

## How the CSV maps to our models

| CSV | Model |
|---|---|
| `draw_date` | `LottoMaxDraw.date` (unique import key) |
| `ball_pool` | Cross-checked against `LottoMaxDraw.era` from `eras.py`; a mismatch is a validation error |
| `source` | `LottoMaxDraw.source` |
| `n1`–`n7` | 7 `LottoMaxNumber` rows, `position` 1–7 |
| `bonus` | 1 `LottoMaxNumber` row, `is_bonus=True`, `position` null |
| `day_of_week` | Not stored (derived from the date) |
