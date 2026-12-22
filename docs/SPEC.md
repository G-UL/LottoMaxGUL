# LottoMaxGUL Feature Spec

## Goal

An unofficial, open-source page to look up Lotto Max winning numbers and see per-number frequency and odds as charts.
It is also a learning project for Django + legacy AngularJS.

## Data sources

| Purpose | Source | Notes |
|---|---|---|
| Full history (one time) | Kaggle `lottizen/canada-lottery-draw-history` → `lotto_max_draws.csv` | CC BY 4.0, from 2009-09-25 |
| Regular updates | Download the same Kaggle dataset again once a week | The dataset is updated weekly |
| Validation | `missing_draws.csv` from the same dataset | Draws that are missing or left out, with reasons |
| (Optional, later) Near-real-time updates | Lottizen API (via RapidAPI, free tier 25 requests/day) | Use `/games/lotto-max/draws?from=`; must show "Data by Lottizen" |

Download with `kagglehub.dataset_download("lottizen/canada-lottery-draw-history")`.
Requires the environment variables `KAGGLE_USERNAME` and `KAGGLE_KEY`.

## Data model

```
Draw
  date        DateField, unique
  era         PositiveSmallInteger (49 | 50 | 52)
  bonus       PositiveSmallInteger, null
  jackpot     DecimalField, null        # fill in if the CSV has it
  source      CharField                 # store the CSV's source column if present
  created_at / updated_at

DrawNumber                             # normalized so frequency is a single GROUP BY
  draw        FK → Draw (related_name="numbers")
  number      PositiveSmallInteger
  position    PositiveSmallInteger (1–7, in sorted order)
  unique_together (draw, number)
```

## REST API (DRF)

| Method | Path | Description |
|---|---|---|
| GET | `/api/draws/?era=&from=&to=&page=` | Draw list (newest first, paginated) |
| GET | `/api/draws/latest/` | Latest draw |
| GET | `/api/stats/frequency/?era=52&last=&include_bonus=false` | Per-number count, opportunities, normalized frequency, expected value |
| GET | `/api/stats/odds/?pool=52` | Odds by number of matches (hypergeometric) |
| GET | `/api/stats/gaps/?era=52` | Draws since each number last appeared (hot/cold) |
| GET | `/api/stats/summary/?era=52` | Sum distribution, odd/even, low/high, consecutive-number ratio |
| GET | `/api/stats/pairs/?era=52&top=20` | Number pairs that most often appear together |
| POST | `/api/check/` `{ "numbers": [7 numbers] }` | How many numbers matched in past draws (draws with 3–7 matches) |

## Reference odds (per line, bonus excluded)

| Matches | 1–50 | 1–52 |
|---|---|---|
| 7/7 | 1 in 99,884,400 | 1 in 133,784,560 |
| 6/7 | 1 in 331,842 | 1 in 424,713 |
| 5/7 | 1 in 5,267 | 1 in 6,435 |
| 4/7 | 1 in 231 | 1 in 269 |
| 3/7 | 1 in 23 | 1 in 26 |

Formula: `C(7,k) * C(N-7, 7-k) / C(N,7)`. The API must compute these values rather than hard-code them; use tests to check them against the table above.

## Frontend views (AngularJS, ngRoute)

1. **`#!/` Home**: latest winning numbers card, next draw date (Tuesday/Friday), main links
2. **`#!/draws`**: draw list table (era filter, date range, pagination)
3. **`#!/frequency`**: per-number frequency bar chart
   - Era toggle (49 / 50 / 52 / all)
   - "Count / normalized frequency" toggle
   - Expected-value reference line
   - Last N draws filter
4. **`#!/odds`**: odds table comparing the old (50) and new (52) formats
5. **`#!/check`**: enter 7 numbers → past match results
6. **`#!/stats`**: hot/cold, pairs table (heatmap style), sum distribution, odd/even ratio
7. **(Later) `#!/simulator`**: "What if I bought a $6 ticket every week for N years?" random simulation

Every page footer: attribution, unofficial notice, independence notice (see CLAUDE.md).

## Phases

- **Phase 1 — Foundation**: Docker Compose dev setup, create the Django project and app, models, `import_kaggle`, `validate_draws`, verify era boundaries
- **Phase 2 — API**: draws, latest, frequency, odds + tests
- **Phase 3 — First screens**: AngularJS skeleton, home, draw list, frequency chart
- **Phase 4 — More statistics**: odds, check, gaps, summary, pairs views
- **Phase 5 — Automation**: weekly `import_kaggle` cron job (see below)
- **Phase 6 — Optional**: simulator, near-real-time updates from the Lottizen API, deployment (gunicorn, PostgreSQL, nginx in Docker)

### Cron example (Phase 5)

Run cron on the host and call into the container:

```
CRON_TZ=America/Toronto
0 9 * * 0  cd /path/to/lottomaxgul && docker compose run --rm web python manage.py import_kaggle >> logs/import.log 2>&1
```

## Validation checks (`validate_draws`)

- Each draw has 7 numbers with no duplicates, and the bonus is not one of the main numbers
- Every number is within its era's range
- The maximum number per era matches 49/50/52
- Every missing Tuesday/Friday (Friday only before 2019-05-14) is explained in `missing_draws.csv`
- Print the total number of draws
